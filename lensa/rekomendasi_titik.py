"""Cek titik + teks rekomendasi terbaru gunung api di sekitar titik (panduan v3.5, P7).

`cek_titik_lengkap(gw, lat, lon, sumber)` menjalankan `lensa.cek_titik.cek_titik` (atribut zona resmi
apa adanya) lalu menambahkan gunung api dalam daftar MAGMA yang berjarak <= radius dari titik,
masing-masing dengan teks rekomendasi terbarunya (VERBATIM) dan jarak garis lurus.

Aturan:
- Tidak ada kesimpulan tentang titik itu. Lensa tidak menyatakan titik berada di dalam atau di luar
  jarak yang tertulis di rekomendasi, dan tidak menyebut tingkat keselamatan.
- Jarak ke gunung adalah jarak garis lurus ke koordinat gunung pada daftar MAGMA, bukan jarak evakuasi.
- Status/level gunung TIDAK ditampilkan di sini (hanya boleh dari status_resmi()).
- Gagal-tertutup: sumber rekomendasi tidak terbaca -> 'tidak_dapat_diperiksa', bukan "tidak ada gunung".
  Rekomendasi yang diambil lebih lama dari `maks_umur_s` disembunyikan (kecuali `mode_beku=True`,
  yang menampilkannya dengan label "Data per ...").
- Field jarak terstruktur (bentuk/makna) adalah informasi turunan Lensa; hanya butir yang yakin dikirim.

`sumber` adalah objek dengan dua metode:
    gunung_api() -> list[{"code","nama","lat","lon"}]
    rekomendasi_terbaru(code) -> {"teks","tanggal","noticenumber","diambil","source_url"} | None
Tersedia dua implementasi: SumberSnapshotB (tabel raw_response milik B) dan SumberLensaDB
(tabel volcano + var_report milik A).
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone

from gerakantanah.lokasi import haversine_km
from gunungapi.ekstraksi_rekomendasi import ekstrak
from lensa.cek_titik import cek_titik

RADIUS_KM = 50.0
MAKS_GUNUNG = 3
MAKS_UMUR_S = 15 * 60
CATATAN = ("Jarak dihitung garis lurus dari titik ke koordinat gunung api pada daftar MAGMA; "
           "bukan jarak evakuasi dan bukan penilaian atas titik ini. Rekomendasi berlaku untuk wilayah "
           "yang disebut di dalam teksnya. Sumber: MAGMA Indonesia, PVMBG. "
           "Aplikasi ini bukan kanal peringatan resmi PVMBG.")
TURUNAN = "Informasi turunan Lensa, bukan informasi resmi PVMBG"


class SumberSnapshotB:
    """Membaca tabel raw_response (gateway B): daftar gunung dari /api/v2/volcano/list dan
    laporan VAR dari respons var yang tersimpan."""

    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def gunung_api(self) -> list[dict]:
        row = self.con.execute(
            "SELECT raw_json FROM raw_response WHERE source_endpoint='/api/v2/volcano/list' "
            "AND status_code=200 ORDER BY fetched_at DESC LIMIT 1").fetchone()
        if not row:
            raise LookupError("daftar gunung api belum ada")
        body = json.loads(row[0])
        data = body.get("data", body) if isinstance(body, dict) else body
        return [{"code": v["ga_code"], "nama": v["ga_nama_gapi"],
                 "lat": v.get("ga_lat_gapi"), "lon": v.get("ga_lon_gapi")} for v in data]

    def rekomendasi_terbaru(self, code: str) -> dict | None:
        from gunungapi.var_db import iter_var
        terbaik = None
        for it in iter_var(self.con, code):
            lap = it["laporan_terakhir"]
            kunci = (lap.get("tanggal") or "", str(lap.get("noticenumber")))
            if terbaik is None or kunci > terbaik[0]:
                terbaik = (kunci, it)
        if terbaik is None:
            return None
        it = terbaik[1]
        lap = it["laporan_terakhir"]
        return {"teks": lap.get("rekomendasi") or "", "tanggal": lap.get("tanggal"),
                "noticenumber": lap.get("noticenumber"), "diambil": it["_fetched_at"],
                "source_url": (it.get("share") or {}).get("url")}


class SumberLensaDB:
    """Membaca tabel volcano dan var_report milik A (lensa/app/db.py)."""

    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def gunung_api(self) -> list[dict]:
        rows = self.con.execute("SELECT code, nama, lat, lon FROM volcano").fetchall()
        if not rows:
            raise LookupError("tabel volcano kosong")
        return [{"code": c, "nama": n, "lat": la, "lon": lo} for c, n, la, lo in rows]

    def rekomendasi_terbaru(self, code: str) -> dict | None:
        r = self.con.execute(
            "SELECT rekomendasi, tanggal, noticenumber, fetched_at, source_url FROM var_report "
            "WHERE code=? ORDER BY tanggal DESC, noticenumber DESC LIMIT 1", (code,)).fetchone()
        if not r:
            return None
        return {"teks": r[0] or "", "tanggal": r[1], "noticenumber": r[2], "diambil": r[3],
                "source_url": r[4]}


def _norm_nama(s: str) -> str:
    s = re.sub(r"\b(gunung|gunungapi|g\.)\b", "", (s or "").lower())
    return re.sub(r"[^a-z0-9]", "", s)


def _nama_di_peta(hasil: dict) -> set[str]:
    """Nama gunung yang disebut atribut zona pada peta zona rekomendasi dan KRB."""
    nama = set()
    for r in hasil.get("hasil", []):
        if r["status"] != "ada_zona":
            continue
        for z in r["zona"]:
            lengkap = z.get("atribut_lengkap", {})
            for k in ("NAMOBJ", "namobj"):
                if lengkap.get(k):
                    nama.add(_norm_nama(str(lengkap[k])))
    return nama


def _umur_s(diambil: str | None, sekarang: datetime) -> float | None:
    if not diambil:
        return None
    try:
        t = datetime.fromisoformat(diambil.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return max(0.0, (sekarang - t).total_seconds())


def _blok_rekomendasi(rek: dict | None, sekarang: datetime, maks_umur_s: float, mode_beku: bool) -> dict:
    if rek is None:
        return {"tampil": False, "alasan": "laporan belum tersedia — lihat MAGMA"}
    umur = _umur_s(rek.get("diambil"), sekarang)
    kedaluwarsa = umur is None or umur > maks_umur_s
    blok = {"diterbitkan": rek.get("tanggal"), "noticenumber": rek.get("noticenumber"),
            "diambil": rek.get("diambil"), "umur_s": None if umur is None else round(umur),
            "kedaluwarsa": kedaluwarsa, "sumber": "MAGMA Indonesia, PVMBG",
            "sumber_url": rek.get("source_url")}
    teks = (rek.get("teks") or "").strip()
    if not teks:
        return {**blok, "tampil": False, "alasan": "laporan terbaru tidak memuat teks rekomendasi — lihat MAGMA"}
    if kedaluwarsa and not mode_beku:
        return {**blok, "tampil": False,
                "alasan": "rekomendasi terkini tidak dapat diverifikasi — lihat MAGMA"}
    blok.update(tampil=True, teks_verbatim=teks)
    if kedaluwarsa and mode_beku:
        blok["label_data"] = f"Data per {rek.get('diambil')}; akses API kompetisi telah berakhir"
    return blok


def _jarak_terstruktur(teks: str) -> list[dict]:
    out = []
    for j in ekstrak(teks)["jarak_km"]:
        if not j["yakin"]:
            continue
        out.append({"nilai_km": j["nilai_km"], "teks_asli": j["teks_asli"], "bentuk": j["bentuk"],
                    "makna": j["makna"], "sektor": j["sektor"], "sungai": j["sungai"],
                    "batas": j["batas"], "kutipan": j["kutipan"]})
    return out


def gunung_sekitar(lat: float, lon: float, sumber, *, radius_km: float = RADIUS_KM,
                   maks: int = MAKS_GUNUNG, nama_di_peta: set[str] | None = None,
                   sekarang: datetime | None = None, maks_umur_s: float = MAKS_UMUR_S,
                   mode_beku: bool = False) -> dict:
    sekarang = sekarang or datetime.now(timezone.utc)
    nama_di_peta = nama_di_peta or set()
    try:
        daftar = sumber.gunung_api()
    except Exception:  # sumber tidak terbaca -> gagal-tertutup
        return {"status": "tidak_dapat_diperiksa", "radius_km": radius_km, "daftar": [],
                "catatan": "Daftar gunung api belum dapat dibaca — lihat MAGMA. " + CATATAN}
    kandidat = []
    for g in daftar:
        if g.get("lat") is None or g.get("lon") is None:
            continue
        d = haversine_km(lat, lon, float(g["lat"]), float(g["lon"]))
        disebut = _norm_nama(g["nama"]) in nama_di_peta
        if d <= radius_km or disebut:
            kandidat.append((not disebut, d, g, disebut))
    kandidat.sort(key=lambda x: (x[0], x[1]))
    hasil = []
    for _, d, g, disebut in kandidat[:maks]:
        try:
            rek = sumber.rekomendasi_terbaru(g["code"])
            blok = _blok_rekomendasi(rek, sekarang, maks_umur_s, mode_beku)
        except Exception:
            blok = {"tampil": False, "alasan": "rekomendasi belum dapat dibaca — lihat MAGMA"}
        item = {"code": g["code"], "nama": g["nama"], "jarak_km": round(d, 1),
                "disebut_pada_peta_zona": disebut, "rekomendasi": blok}
        if blok.get("tampil"):
            item["jarak_terstruktur"] = _jarak_terstruktur(blok["teks_verbatim"])
            item["turunan"] = True
            item["catatan_turunan"] = TURUNAN
        hasil.append(item)
    if not hasil:
        terdekat = None
        pilihan = [(haversine_km(lat, lon, float(g["lat"]), float(g["lon"])), g) for g in daftar
                   if g.get("lat") is not None and g.get("lon") is not None]
        if pilihan:
            d, g = min(pilihan, key=lambda x: x[0])
            terdekat = {"code": g["code"], "nama": g["nama"], "jarak_km": round(d, 1)}
        return {"status": "tidak_ada_dalam_radius", "radius_km": radius_km, "daftar": [],
                "terdekat": terdekat,
                "catatan": (f"Tidak ada gunung api pada daftar MAGMA dalam jarak {radius_km:g} km dari titik. "
                            "Ini hanya hasil hitungan jarak, bukan penilaian atas titik. " + CATATAN)}
    return {"status": "ada", "radius_km": radius_km, "daftar": hasil, "catatan": CATATAN}


def cek_titik_lengkap(gw, lat, lon, sumber, *, radius_km: float = RADIUS_KM, maks: int = MAKS_GUNUNG,
                      maks_umur_s: float = MAKS_UMUR_S, mode_beku: bool = False,
                      sekarang: datetime | None = None) -> dict:
    hasil = cek_titik(gw, lat, lon)
    hasil["gunung_api_terdekat"] = gunung_sekitar(
        hasil["lat"], hasil["lon"], sumber, radius_km=radius_km, maks=maks,
        nama_di_peta=_nama_di_peta(hasil), sekarang=sekarang, maks_umur_s=maks_umur_s,
        mode_beku=mode_beku)
    return hasil


def teks(h: dict) -> str:
    from lensa.cek_titik import teks as teks_zona
    out = [teks_zona(h)]
    g = h["gunung_api_terdekat"]
    out.append("")
    if g["status"] == "tidak_dapat_diperiksa":
        out.append("Gunung api di sekitar titik: belum dapat diperiksa — lihat MAGMA")
    elif g["status"] == "tidak_ada_dalam_radius":
        t = g["terdekat"]
        out.append(f"Gunung api dalam {g['radius_km']:g} km: tidak ada pada daftar MAGMA"
                   + (f" (terdekat: {t['nama']}, {t['jarak_km']} km)" if t else ""))
    else:
        for it in g["daftar"]:
            tanda = " [disebut pada peta zona]" if it["disebut_pada_peta_zona"] else ""
            out.append(f"Gunung {it['nama']} — {it['jarak_km']} km dari titik{tanda}")
            r = it["rekomendasi"]
            if r.get("tampil"):
                out.append(f"  Rekomendasi PVMBG (laporan {r['diterbitkan']}, no. {r['noticenumber']}):")
                out.append("  " + " ".join(r["teks_verbatim"].split()))
                if r.get("label_data"):
                    out.append("  " + r["label_data"])
            else:
                out.append("  Rekomendasi: " + r["alasan"])
    out.append(g["catatan"])
    return "\n".join(out)


if __name__ == "__main__":
    import sys

    from lensa.gateway import DB_PATH, Gateway
    con = sqlite3.connect(DB_PATH)
    print(teks(cek_titik_lengkap(Gateway(), sys.argv[1], sys.argv[2], SumberSnapshotB(con),
                                 mode_beku="--beku" in sys.argv)))
