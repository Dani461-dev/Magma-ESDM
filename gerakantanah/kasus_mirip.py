"""Kasus mirip (panduan v3.5, P1): untuk satu kajian PVMBG, cari tiga kajian dari kabupaten/kota lain
yang kejadiannya paling mirip, lalu tampilkan rekomendasi PVMBG di sana APA ADANYA.

Dua metode dibandingkan pada kueri yang sama:
  bm25  BM25 leksikal (ditulis sendiri, tanpa dependensi)
  e5    embedding intfloat/multilingual-e5-small, cosine

Yang dibandingkan adalah bagian kejadian kajian (situasi + faktor penyebab + mekanisme), bukan
rekomendasinya, supaya "mirip" berarti kejadiannya serupa. Lensa tidak menilai apakah rekomendasi
di tempat lain berlaku di tempat ini; keduanya ditampilkan berdampingan dengan label turunan.

    python -m gerakantanah.kasus_mirip siapkan      # hitung & simpan embedding e5 (unduh model sekali)
    python -m gerakantanah.kasus_mirip contoh <id>  # tampilkan hasil kedua metode untuk satu kajian
"""
from __future__ import annotations

import math
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from lensa.gateway import DB_PATH

MODEL_E5 = "intfloat/multilingual-e5-small"
CACHE_E5 = Path("data/emb_e5_small.npz")
MAKS_KARAKTER = 1800
SUMBER = "MAGMA Indonesia, PVMBG"
LABEL_TURUNAN = "Informasi turunan Lensa, bukan informasi resmi PVMBG"
CATATAN = ("Kemiripan dihitung otomatis dari teks kejadian kajian. Rekomendasi di bawah adalah kutipan "
           "PVMBG untuk lokasi lain dan belum tentu berlaku di lokasi ini. Aplikasi ini bukan kanal "
           "peringatan resmi PVMBG.")

STOP = set("yang dan di ke dari pada untuk dengan ini itu atau adalah dalam oleh juga sebagai akibat "
           "tersebut terjadi karena serta dapat sehingga maka telah sudah lebih agar bagian secara "
           "umum tidak ada antara hingga sekitar sebesar berupa yaitu ( ) gambar".split())

# awal: judul bagian kejadian (bernomor atau tidak); akhir: rekomendasi/kesimpulan
_RE_AWAL = re.compile(r"(?:\b\d\.\s*)?(?:Situasi(?: dan Dampak)?(?: Gerakan Tanah)?|Faktor Penyebab|"
                      r"Mekanisme Terjadinya)\b")
_RE_AKHIR = re.compile(r"(?:\b\d\.\s*)?(?:Rekomendasi(?: Teknis)?|Kesimpulan(?: dan Rekomendasi)?)\b")


def bagian_kejadian(deskripsi: str | None) -> str | None:
    """Teks dari judul bagian kejadian (Situasi / Faktor Penyebab / Mekanisme) sampai sebelum Rekomendasi atau
    Kesimpulan, dipotong. None kalau tidak ketemu, misalnya laporan zonasi."""
    if not deskripsi:
        return None
    t = re.sub(r"\s+", " ", deskripsi)
    m = _RE_AWAL.search(t)
    if not m:
        return None
    sisa = t[m.start():]
    e = _RE_AKHIR.search(sisa, 200)
    if e:
        sisa = sisa[: e.start()]
    sisa = re.sub(r"\(\s*Gambar[^)]*\)", " ", sisa)
    sisa = re.sub(r"\s+", " ", sisa).strip()
    return sisa[:MAKS_KARAKTER] if len(sisa) >= 200 else None


def _token(s: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1]


class BM25:
    def __init__(self, dokumen: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(_token(d)) for d in dokumen]
        self.dl = np.array([sum(c.values()) for c in self.tf], dtype=float)
        self.avg = self.dl.mean() if len(dokumen) else 0.0
        df: Counter = Counter()
        for c in self.tf:
            df.update(c.keys())
        n = len(dokumen)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def skor(self, kueri: str) -> np.ndarray:
        out = np.zeros(len(self.tf))
        for w in set(_token(kueri)):
            idf = self.idf.get(w)
            if idf is None:
                continue
            for i, c in enumerate(self.tf):
                f = c.get(w, 0)
                if f:
                    out[i] += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.dl[i] / self.avg))
        return out


def muat_korpus(con: sqlite3.Connection) -> list[dict]:
    baris = con.execute(
        "SELECT id, judul, kabupaten_kota, provinsi, lahan_relokasi, deskripsi_teks, rekomendasi_teks, "
        "share_url FROM kajian ORDER BY id").fetchall()
    out = []
    for (i, judul, kab, prov, relok, desk, rek, url) in baris:
        kej = bagian_kejadian(desk)
        if kej and rek and len(rek) > 100 and kab:
            out.append({"id": i, "judul": judul, "kabupaten": kab, "provinsi": prov,
                        "relokasi": bool(relok), "kejadian": kej, "rekomendasi": rek, "url": url})
    return out


def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_E5)


def siapkan_e5(korpus: list[dict], paksa: bool = False) -> np.ndarray:
    ids = [d["id"] for d in korpus]
    if CACHE_E5.exists() and not paksa:
        z = np.load(CACHE_E5, allow_pickle=True)
        if list(z["ids"]) == ids:
            return z["emb"]
    emb = _model().encode(["passage: " + d["kejadian"] for d in korpus], normalize_embeddings=True,
                          batch_size=16, show_progress_bar=False)
    CACHE_E5.parent.mkdir(parents=True, exist_ok=True)
    np.savez(CACHE_E5, ids=np.array(ids), emb=emb)
    return emb


class Pencari:
    def __init__(self, korpus: list[dict], emb: np.ndarray | None = None):
        self.k = korpus
        self.idx = {d["id"]: i for i, d in enumerate(korpus)}
        self.bm25 = BM25([d["kejadian"] for d in korpus])
        self.emb = emb

    def _skor(self, id_kajian: str, metode: str) -> np.ndarray:
        i = self.idx[id_kajian]
        if metode == "bm25":
            return self.bm25.skor(self.k[i]["kejadian"])
        if metode == "e5":
            if self.emb is None:
                raise RuntimeError("embedding e5 belum disiapkan")
            return self.emb @ self.emb[i]
        raise ValueError(metode)

    def peringkat(self, id_kajian: str, metode: str, k: int = 3) -> list[tuple[str, float]]:
        """Id kajian dari kabupaten/kota LAIN, skor tertinggi dulu."""
        if id_kajian not in self.idx:
            return []
        s = self._skor(id_kajian, metode)
        kab = self.k[self.idx[id_kajian]]["kabupaten"]
        urut = [j for j in np.argsort(-s) if self.k[j]["id"] != id_kajian and self.k[j]["kabupaten"] != kab]
        return [(self.k[j]["id"], float(s[j])) for j in urut[:k]]

    def kasus_mirip(self, id_kajian: str, metode: str = "e5", k: int = 3) -> dict:
        """Keluaran untuk A/D. Gagal-tertutup: kajian tanpa bagian kejadian -> tidak_tersedia."""
        if id_kajian not in self.idx:
            return {"status": "tidak_tersedia", "alasan": "kajian ini tidak punya teks kejadian dan rekomendasi "
                    "yang dapat dibandingkan", "turunan": True, "label": LABEL_TURUNAN}
        hasil = []
        for (j, skor) in self.peringkat(id_kajian, metode, k):
            d = self.k[self.idx[j]]
            hasil.append({"id": d["id"], "judul": d["judul"], "kabupaten_kota": d["kabupaten"],
                          "provinsi": d["provinsi"], "lahan_relokasi": d["relokasi"],
                          "rekomendasi_pvmbg": d["rekomendasi"], "tautan": d["url"],
                          "skor": round(skor, 4)})
        return {"status": "ada" if hasil else "tidak_ada_pembanding", "metode": metode, "kasus": hasil,
                "sumber": SUMBER, "turunan": True, "label": LABEL_TURUNAN, "catatan": CATATAN}


def buka() -> Pencari:
    con = sqlite3.connect(DB_PATH)
    k = muat_korpus(con)
    emb = np.load(CACHE_E5, allow_pickle=True)["emb"] if CACHE_E5.exists() else None
    if emb is not None and len(emb) != len(k):
        emb = None
    return Pencari(k, emb)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "siapkan":
        con = sqlite3.connect(DB_PATH)
        k = muat_korpus(con)
        siapkan_e5(k, paksa="--paksa" in sys.argv)
        print(f"korpus {len(k)} kajian; embedding disimpan di {CACHE_E5}")
    elif cmd == "contoh" and len(sys.argv) > 2:
        p = buka()
        for m in ("bm25", "e5"):
            r = p.kasus_mirip(sys.argv[2], m)
            print(m, r["status"])
            for c in r.get("kasus", []):
                print("  ", c["skor"], c["kabupaten_kota"], "|", c["judul"][:70])
    else:
        print(__doc__)
