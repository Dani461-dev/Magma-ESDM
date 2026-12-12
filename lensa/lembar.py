"""Data untuk lembar cetak (panduan v3.5): Lembar Desa (P9) dan Lembar Perubahan (P2).
Daftar Fasilitas untuk BPBD (P11) ada di lensa/fasilitas.py.

B hanya menyerahkan DATA (dict JSON); tata letak A4, QR, dan CSS cetak ada di frontend (D1/D2).
Aturan yang berlaku di semua lembar:
- Kutipan PVMBG VERBATIM; kolom turunan berlabel "Informasi turunan Lensa, bukan informasi resmi PVMBG".
- Tanggal cetak, "Cek MAGMA untuk informasi terkini", sumber, dan "bukan peringatan resmi PVMBG" selalu ada.
- Tanpa kesimpulan "aman/tidak aman" dan tanpa saran tindakan buatan Lensa.
- Gagal-tertutup per bagian: bagian yang tidak dapat diperiksa bertanda `tidak_dapat_diperiksa`
  (bukan "kosong"), dan bagian lain tetap terisi.
- Koordinat dipakai sekali untuk menyusun respons dan tidak disimpan.
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from gerakantanah.butir import jenis_terbanyak
from gerakantanah.lokasi import kajian_sekitar, zona_resmi
from gunungapi.ekstraksi_rekomendasi import ekstrak
from gunungapi.rekomendasi_versi import diff_kata, perubahan_entitas
from lensa import fasilitas as fas
from lensa.cek_titik import cek_titik, validasi
from lensa.gateway import DB_PATH
from lensa.rekomendasi_titik import gunung_sekitar

KONTAK_BPBD = Path(__file__).resolve().parent.parent / "data" / "kontak_bpbd.json"
SUMBER = "MAGMA Indonesia, PVMBG"
TURUNAN = "Informasi turunan Lensa, bukan informasi resmi PVMBG"
KALIMAT_CETAK = ["Cek MAGMA untuk informasi terkini.", "Sumber: MAGMA Indonesia, PVMBG",
                 "Lembar ini bukan peringatan resmi PVMBG."]
LABEL_KAJIAN_KOSONG = ("Belum ada kajian PVMBG di sekitar titik ini. Kajian dibuat atas permintaan daerah, "
                       "jadi ketiadaan kajian tidak berarti tidak ada bahaya.")
Fetcher = Callable[[str, dict], tuple]


class _GW:
    """Adapter fetcher -> antarmuka gw.get milik cek_titik."""
    def __init__(self, fetcher: Fetcher):
        self.fetcher = fetcher

    def get(self, path, params=None, *, auth=False, max_age_s=None):
        return self.fetcher(path, params)


def _aman(fn, *a, **kw):
    """Jalankan satu bagian lembar; kegagalan menjadi 'tidak_dapat_diperiksa', bukan data kosong."""
    try:
        return fn(*a, **kw)
    except Exception as e:  # noqa: BLE001
        return {"status": "tidak_dapat_diperiksa", "alasan": type(e).__name__,
                "catatan": "Bagian ini belum dapat disusun — lihat MAGMA."}


def kontak_bpbd(kabupaten: str | None) -> dict:
    """Teks statis dari situs resmi kabupaten, diisi manual di data/kontak_bpbd.json (dengan tautan sumber).
    Tidak pernah diisi dari tebakan; kalau kosong, lembar menulis 'belum diisi'."""
    if not kabupaten:
        return {"status": "belum_diisi"}
    try:
        # kunci berkas = nama tanpa awalan; "KABUPATEN GARUT" (bentuk di data kajian) dan "Garut" sama-sama ketemu
        kunci = re.sub(r"^(?:kabupaten|kab\.?|kota)\s+", "", re.sub(r"\s+", " ", kabupaten.strip().lower()))
        d = json.loads(KONTAK_BPBD.read_text(encoding="utf-8")).get(kunci)
    except ValueError:      # JSON rusak: jangan diam-diam seolah belum diisi
        return {"status": "belum_diisi", "catatan": "Berkas kontak BPBD tidak terbaca (format JSON salah); "
                "kontak tidak ditampilkan."}
    except OSError:
        d = None
    if not d or not d.get("telepon") or not d.get("sumber_url"):
        return {"status": "belum_diisi", "catatan": "Kontak BPBD diisi manual dari situs resmi kabupaten."}
    return {"status": "ada", "nama": d.get("nama"), "telepon": d["telepon"], "sumber_url": d["sumber_url"],
            "diambil": d.get("diambil"), "catatan": "Teks statis dari situs resmi; periksa ulang sebelum dicetak."}


def _kajian_blok(lat, lon, radius_km, con) -> dict:
    k = kajian_sekitar(lat, lon, radius_km, con=con)
    items = []
    for h in k["hasil"]:
        r = con.execute("SELECT rekomendasi_teks, rekomendasi_sumber FROM kajian WHERE id=?",
                        (h["id"],)).fetchone()
        items.append({**{x: h[x] for x in ("id", "judul", "tanggal", "kabupaten_kota", "kecamatan",
                                           "jarak_km", "lahan_relokasi", "url")},
                      "rekomendasi_asli": (r[0] if r and r[0] else None),
                      "rekomendasi_tampil": bool(r and r[0]),
                      "rekomendasi_catatan": None if (r and r[0]) else
                      "Teks rekomendasi tidak tersedia dari API; baca di halaman MAGMA.",
                      "sumber": SUMBER})
    return {"status": "ada" if items else "kosong", "radius_km": k["radius_km"], "jumlah": len(items),
            "hasil": items, "label_kosong": None if items else LABEL_KAJIAN_KOSONG,
            "catatan": k["catatan"], "turunan_jarak": True}


def _zona_blok(lat, lon, fetcher) -> dict:
    gw = _GW(fetcher)
    garis = cek_titik(gw, lat, lon)
    gt = zona_resmi(lat, lon, fetcher=fetcher)
    return {"status": "ada", "lapisan": [*gt["hasil"], *[r for r in garis["hasil"]
                                                         if r["lapisan"] != "pmbgi:zkgt_indonesia"]],
            "catatan": garis["catatan"] + " " + gt["catatan"], "sumber": SUMBER,
            "peta": garis}


def data_lembar_desa(lat, lon, *, nama: str | None = None, kabupaten: str | None = None,
                     radius_kajian_km: float = 10, radius_fasilitas_km: float = 5,
                     batas_fasilitas_per_jenis: int = 5, con: sqlite3.Connection | None = None,
                     fetcher: Fetcher, sumber_gunung, mode_beku: bool = False,
                     sekarang: datetime | None = None, base_url: str = "",
                     pencari_kasus=None, metode_kasus: str = "e5") -> dict:
    lat, lon = validasi(lat, lon)
    c = con or sqlite3.connect(DB_PATH)
    sekarang = sekarang or datetime.now(timezone.utc)
    zona = _aman(_zona_blok, lat, lon, fetcher)
    gunung = _aman(lambda: gunung_sekitar(
        lat, lon, sumber_gunung, mode_beku=mode_beku, sekarang=sekarang,
        nama_di_peta=_nama_peta(zona)))
    kajian = _aman(_kajian_blok, lat, lon, radius_kajian_km, c)

    def _fas():
        f = fas.fasilitas_sekitar(lat, lon, radius_fasilitas_km, con=c, batas=10_000)
        per, ringkas = {}, []
        for h in f["hasil"]:
            per.setdefault(h["jenis"], [])
            if len(per[h["jenis"]]) < batas_fasilitas_per_jenis:
                per[h["jenis"]].append(h)
        for j in per:
            ringkas.append({"jenis": j, "nama_jenis": fas.NAMA_JENIS[j],
                            "ditampilkan": len(per[j]),
                            "total_dalam_radius": sum(1 for h in f["hasil"] if h["jenis"] == j),
                            "hasil": per[j]})
        return {"status": "ada" if f["hasil"] else "kosong", "radius_km": radius_fasilitas_km,
                "per_jenis": ringkas, "ringkasan_zona": fas.ringkasan_zona(f["hasil"]),
                "label": fas.LABEL_OSM, "lisensi": fas.LISENSI, "catatan": f["catatan"]}

    def _kasus():
        """Kasus mirip dari kajian terdekat yang punya bagian kejadian. Tanpa pencari: belum_tersedia."""
        if pencari_kasus is None:
            return {"status": "belum_tersedia"}
        if not isinstance(kajian, dict) or not kajian.get("hasil"):
            return {"status": "tidak_ada_kajian_acuan",
                    "alasan": "tidak ada kajian PVMBG di sekitar titik ini sebagai acuan kemiripan",
                    "turunan": True}
        for h in kajian["hasil"]:
            if h["id"] in pencari_kasus.idx:
                r = pencari_kasus.kasus_mirip(h["id"], metode_kasus)
                return {**r, "berdasarkan_kajian": {"id": h["id"], "judul": h["judul"], "tautan": h["url"]}}
        return {"status": "tidak_tersedia", "turunan": True,
                "alasan": "kajian di sekitar titik ini tidak memuat bagian kejadian yang dapat dibandingkan"}

    return {
        "jenis_lembar": "desa", "nama": nama, "lat": lat, "lon": lon, "radius_kajian_km": radius_kajian_km,
        "zona_resmi": zona, "gunung_api_terdekat": gunung, "kajian_sekitar": kajian,
        "fasilitas": _aman(_fas),
        "kasus_mirip": _aman(_kasus),
        "jenis_tindakan_terbanyak": (_aman(lambda: jenis_terbanyak(c, kabupaten, bandingkan_lainnya=True))
                                     if kabupaten else {"status": "belum_tersedia"}),
        "kontak_bpbd": kontak_bpbd(kabupaten),
        "tanggal_cetak": sekarang.isoformat(),
        "tautan_versi_terkini": f"{base_url}/lembar/desa?lat={lat}&lon={lon}",
        "kalimat_wajib": KALIMAT_CETAK, "sumber": SUMBER, "diterbitkan": None,
        "diambil": sekarang.isoformat(), "kedaluwarsa": False, "turunan": True,
        "catatan_turunan": TURUNAN, "mode_beku": mode_beku,
        "privasi": "Koordinat dipakai sekali untuk menyusun lembar ini dan tidak disimpan.",
    }


def _nama_peta(zona: dict) -> set[str]:
    from lensa.rekomendasi_titik import _nama_di_peta
    if zona.get("status") != "ada":
        return set()
    return _nama_di_peta(zona["peta"])


# ---------------------------------------------------------------- Lembar Perubahan (P2)

def muat_versi_unik(con: sqlite3.Connection, code: str) -> list[dict]:
    rows = con.execute("""SELECT urutan, teks_verbatim, pertama_tanggal, terakhir_tanggal, jumlah_laporan,
        berganti_ganti, celah_arsip_sebelum, share_url FROM rekomendasi_versi_unik WHERE code=?
        ORDER BY urutan""", (code,)).fetchall()
    return [{"urutan": r[0], "teks_verbatim": r[1], "pertama_tanggal": r[2], "terakhir_tanggal": r[3],
             "jumlah_laporan": r[4], "berganti_ganti": bool(r[5]), "celah_arsip_sebelum": bool(r[6]),
             "share_url": r[7]} for r in rows]


def _kunci_field(j: dict) -> tuple:
    return (j["nilai_km"], j["bentuk"], j["makna"], j["sektor"])


def _field(teks: str) -> list[dict]:
    return [{"nilai_km": j["nilai_km"], "bentuk": j["bentuk"], "makna": j["makna"], "sektor": j["sektor"],
             "sungai": j["sungai"], "batas": j["batas"], "teks_asli": j["teks_asli"]}
            for j in ekstrak(teks)["jarak_km"] if j["yakin"]]


def data_lembar_perubahan(code: str, versi_unik: list[dict], *, nama_gunung: str | None = None,
                          sekarang: datetime | None = None, base_url: str = "") -> dict:
    """Versi terakhir vs sebelumnya dari daftar versi unik (urut waktu). `versi_unik` bisa dari
    muat_versi_unik() (tabel B) atau dibangun A dari var_report."""
    sekarang = sekarang or datetime.now(timezone.utc)
    dasar = {"jenis_lembar": "perubahan", "code": code, "nama_gunung": nama_gunung,
             "tanggal_cetak": sekarang.isoformat(),
             "tautan_versi_terkini": f"{base_url}/gunung/{code}/rekomendasi",
             "kalimat_wajib": KALIMAT_CETAK, "sumber": SUMBER, "diambil": sekarang.isoformat(),
             "kedaluwarsa": False, "turunan": True, "catatan_turunan": TURUNAN}
    if not versi_unik:
        return {**dasar, "status": "belum_tersedia",
                "catatan": "Riwayat rekomendasi belum tersedia — lihat MAGMA."}
    baru = versi_unik[-1]
    lama = versi_unik[-2] if len(versi_unik) >= 2 else None
    out = {**dasar, "status": "ada", "jumlah_versi": len(versi_unik),
           "baru": {"urutan": baru["urutan"], "teks_verbatim": baru["teks_verbatim"],
                    "berlaku_sejak": baru["pertama_tanggal"], "terakhir_dilihat": baru["terakhir_tanggal"],
                    "jumlah_laporan": baru["jumlah_laporan"], "share_url": baru.get("share_url"),
                    "field": _field(baru["teks_verbatim"])}}
    if lama is None:
        out["lama"] = None
        out["catatan"] = "Baru satu versi rekomendasi yang tercatat; belum ada perubahan untuk dibandingkan."
        return out
    out["lama"] = {"urutan": lama["urutan"], "teks_verbatim": lama["teks_verbatim"],
                   "berlaku_sejak": lama["pertama_tanggal"], "sampai": lama["terakhir_tanggal"],
                   "jumlah_laporan": lama["jumlah_laporan"], "field": _field(lama["teks_verbatim"])}
    ka = {_kunci_field(j): j for j in out["lama"]["field"]}
    kb = {_kunci_field(j): j for j in out["baru"]["field"]}
    out["perubahan_teks"] = diff_kata(lama["teks_verbatim"], baru["teks_verbatim"])
    out["perubahan_entitas"] = perubahan_entitas(lama["teks_verbatim"], baru["teks_verbatim"])
    out["perubahan_field"] = {"dihapus": [ka[k] for k in ka if k not in kb],
                              "ditambah": [kb[k] for k in kb if k not in ka]}
    out["tidak_ada_perubahan_terstruktur"] = not out["perubahan_field"]["dihapus"] \
        and not out["perubahan_field"]["ditambah"]
    out["peringatan_data"] = []
    if baru.get("berganti_ganti") or lama.get("berganti_ganti"):
        out["peringatan_data"].append("Teks rekomendasi pernah berganti-ganti antara beberapa versi; "
                                      "baca riwayat lengkap di Jejak Rekomendasi.")
    if baru.get("celah_arsip_sebelum"):
        out["peringatan_data"].append("Arsip Lensa berlubang sebelum versi ini; versi mungkin berlaku lebih awal.")
    return out
