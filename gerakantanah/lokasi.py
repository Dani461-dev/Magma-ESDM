"""Fungsi titik untuk gerakan tanah (panduan v3.5, W4). Diserahkan ke A sebagai fungsi Python;
B tidak menulis endpoint.

  kajian_sekitar(lat, lon, radius_km)  kajian PVMBG terdekat (haversine), terdekat dulu
  zona_resmi(lat, lon)                 atribut ZKGT + prakiraan bulan berjalan, APA ADANYA
  sebaran_kabupaten()                  jumlah kajian per kabupaten/kota (untuk pembanding)

Semua keluaran membawa sumber, waktu ambil, dan tanda turunan sesuai kontrak data v3.5.
`zona_resmi` menerima `fetcher` supaya nanti bisa lewat proxy WMS milik A.
"""
from __future__ import annotations

import json
import math
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Callable

from lensa.cek_titik import WMS_PATH, params_featureinfo, ringkas_fitur, validasi
from lensa.gateway import DB_PATH, Gateway

SUMBER = "MAGMA Indonesia, PVMBG"
WIB = timezone(timedelta(hours=7))
R_BUMI_KM = 6371.0088
RADIUS_MAKS_KM = 100
CACHE_WMS_S = 24 * 3600
CATATAN_ZONA = ("Atribut peta ditampilkan apa adanya dari PVMBG. Ketiadaan zona pada peta tidak "
                "berarti tidak ada bahaya. Aplikasi ini bukan kanal peringatan resmi PVMBG.")
# label kolom dari Lensa; nilai tetap verbatim
TAMPIL_ZONA = {
    "zkgt": [("unsur", "Kelas zona kerentanan"), ("keterangan", "Keterangan"),
             ("tahun", "Tahun peta"), ("wilayah", "Wilayah peta")],
    "prakiraan": [("zona_perki", "Zona prakiraan bulan ini"), ("unsur", "Kelas zona kerentanan (peta dasar)"),
                  ("keterangan", "Keterangan"), ("wilayah", "Wilayah peta")],
}

Fetcher = Callable[[str, dict], tuple]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_BUMI_KM * math.asin(math.sqrt(a))


def _con(con):
    return con if con is not None else sqlite3.connect(DB_PATH)


def kajian_sekitar(lat, lon, radius_km: float = 10, con: sqlite3.Connection | None = None,
                   batas: int = 20) -> dict:
    lat, lon = validasi(lat, lon)
    radius_km = float(radius_km)
    if not 0 < radius_km <= RADIUS_MAKS_KM:
        raise ValueError(f"radius_km harus di antara 0 dan {RADIUS_MAKS_KM}")
    c = _con(con)
    total, berkoord = c.execute("SELECT COUNT(*), COUNT(lat) FROM kajian").fetchone()
    hasil = []
    for (kid, judul, tanggal, kab, kec, klat, klon, relok, url, fa) in c.execute(
            """SELECT id, judul, tanggal, kabupaten_kota, kecamatan, lat, lon, lahan_relokasi,
               share_url, fetched_at FROM kajian WHERE lat IS NOT NULL"""):
        d = haversine_km(lat, lon, klat, klon)
        if d <= radius_km:
            hasil.append({"id": kid, "judul": judul, "tanggal": tanggal, "kabupaten_kota": kab,
                          "kecamatan": kec, "lat": klat, "lon": klon, "jarak_km": round(d, 2),
                          "lahan_relokasi": bool(relok), "url": url, "diambil": fa})
    hasil.sort(key=lambda h: h["jarak_km"])
    return {"lat": lat, "lon": lon, "radius_km": radius_km, "jumlah": len(hasil),
            "hasil": hasil[:batas], "sumber": SUMBER, "turunan": True,
            "dihitung_at": datetime.now(timezone.utc).isoformat(),
            "catatan": (f"Hanya {berkoord} dari {total} kajian memiliki koordinat valid di API. "
                        "Kajian tanpa koordinat tidak muncul di sini; cari per kabupaten/kota. "
                        "Jarak dihitung Lensa (garis lurus), bukan informasi resmi PVMBG.")}


def lapisan_prakiraan(waktu: datetime | None = None) -> str:
    w = (waktu or datetime.now(WIB)).astimezone(WIB)
    return f"pmbgi:prakiraan_{w.year}_{w.month:02d}"


def _fetcher_bawaan() -> Fetcher:
    gw = Gateway()
    return lambda path, params: gw.get(path, params, auth=False, max_age_s=CACHE_WMS_S)


def zona_resmi(lat, lon, fetcher: Fetcher | None = None, waktu: datetime | None = None) -> dict:
    lat, lon = validasi(lat, lon)
    fetch = fetcher or _fetcher_bawaan()
    lapisan = [("zkgt", "pmbgi:zkgt_indonesia", "Zona Kerentanan Gerakan Tanah"),
               ("prakiraan", lapisan_prakiraan(waktu),
                "Prakiraan Wilayah Potensi Gerakan Tanah " + lapisan_prakiraan(waktu)[-7:].replace("_", "-"))]
    hasil = []
    for kunci, layer, nama in lapisan:
        try:
            http, body = fetch(WMS_PATH, params_featureinfo(layer, lat, lon))
            status, zona = ringkas_fitur(layer, body) if http == 200 else ("tidak_dapat_diperiksa", [])
        except Exception as e:  # jaringan/kuota/proxy mati -> gagal-tertutup
            http, status, zona = type(e).__name__, "tidak_dapat_diperiksa", []
        for z in zona:
            props = z["atribut_lengkap"]
            z["tampil"] = [{"label": lbl, "nilai": props[k]} for k, lbl in TAMPIL_ZONA[kunci]
                           if props.get(k) not in (None, "")]
        hasil.append({"lapisan": layer, "nama_lapisan": nama, "status": status, "zona": zona, "http": http})
    return {"lat": lat, "lon": lon, "hasil": hasil, "sumber": SUMBER, "turunan": False,
            "diambil": datetime.now(timezone.utc).isoformat(), "catatan": CATATAN_ZONA}


def sebaran_kabupaten(con: sqlite3.Connection | None = None, provinsi: str | None = None) -> list[dict]:
    """Jumlah kajian per kabupaten/kota, dipisah kejadian gerakan tanah vs lahan relokasi."""
    c = _con(con)
    q = """SELECT kabupaten_kota, provinsi, COUNT(*), SUM(lahan_relokasi), MIN(tanggal), MAX(tanggal)
           FROM kajian WHERE kabupaten_kota IS NOT NULL {} GROUP BY kabupaten_kota, provinsi
           ORDER BY COUNT(*) DESC, kabupaten_kota"""
    rows = c.execute(q.format("AND provinsi = ?" if provinsi else ""),
                     (provinsi.upper(),) if provinsi else ()).fetchall()
    return [{"kabupaten_kota": k, "provinsi": p, "jumlah_kajian": n, "lahan_relokasi": r or 0,
             "kejadian_gerakan_tanah": n - (r or 0), "tanggal_pertama": t0, "tanggal_terakhir": t1}
            for k, p, n, r, t0, t1 in rows]


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3:
        lat, lon = sys.argv[1], sys.argv[2]
        print(json.dumps(kajian_sekitar(lat, lon, float(sys.argv[3]) if len(sys.argv) > 3 else 25),
                         ensure_ascii=False, indent=1))
        print(json.dumps(zona_resmi(lat, lon), ensure_ascii=False, indent=1)[:2500])
    else:
        for r in sebaran_kabupaten()[:20]:
            print(r)
