"""Fasilitas penting dari OpenStreetMap + kelas zona resminya (panduan v3.5, P10 dan P11).

Alur:
  1. lensa.osm_tarik            -> data/osm/raw_<wilayah>.json (sekali per wilayah)
  2. muat_osm / simpan_osm      -> tabel `fasilitas` di SQLite
  3. cocokkan_zona              -> tabel `fasilitas_zona`: GetFeatureInfo ZKGT per fasilitas KESEHATAN,
                                   SEKALI, disimpan. Sekolah dan kantor desa hanya ditampilkan lokasinya.
  4. fasilitas_sekitar / ringkasan_zona / daftar_csv -> keluaran untuk A dan D.

Aturan:
- Kelas zona dikutip APA ADANYA dari PVMBG. Hitungan bersifat deskriptif ("3 puskesmas/klinik berada di
  zona … Menengah"); tanpa kata penilaian, tanpa urutan prioritas.
- Fasilitas yang zonanya belum dicocokkan atau gagal diperiksa tertulis 'belum dicocokkan' /
  'tidak dapat diperiksa', BUKAN "tidak ada zona".
- Data OpenStreetMap berlisensi ODbL: label "Data fasilitas dari OpenStreetMap, mungkin tidak lengkap".
- BPBD yang memutuskan dan menghubungi fasilitas lewat jalur resmi; Lensa tidak mengirim apa pun ke fasilitas.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from gerakantanah.lokasi import haversine_km
from lensa.cek_titik import WMS_PATH, params_featureinfo, ringkas_fitur, validasi
from lensa.gateway import DB_PATH

OSM_DIR = Path(__file__).resolve().parent.parent / "data" / "osm"
LAPISAN_ZONA = "pmbgi:zkgt_indonesia"
JENIS = ("rumah_sakit", "puskesmas_klinik", "sekolah", "kantor_desa", "titik_kumpul")
JENIS_KESEHATAN = ("rumah_sakit", "puskesmas_klinik")
NAMA_JENIS = {"rumah_sakit": "rumah sakit", "puskesmas_klinik": "puskesmas/klinik",
              "sekolah": "sekolah", "kantor_desa": "kantor pemerintahan setempat",
              "titik_kumpul": "titik kumpul tercatat"}
LABEL_OSM = "Data fasilitas dari OpenStreetMap, mungkin tidak lengkap."
LABEL_KUMPUL = ("Titik kumpul tercatat di OpenStreetMap, belum tentu ditetapkan BPBD. "
                "Ikuti arahan BPBD dan petugas setempat.")
LISENSI = "Data © kontributor OpenStreetMap, lisensi ODbL (openstreetmap.org/copyright)"
SUMBER_ZONA = "MAGMA Indonesia, PVMBG"
CATATAN_BPBD = ("BPBD yang memutuskan dan menghubungi fasilitas lewat jalur resmi mereka. "
                "Lensa tidak mengirim pengumuman ke fasilitas.")
CACHE_WMS_S = 24 * 3600
Fetcher = Callable[[str, dict], tuple]


def klasifikasi(tags: dict) -> str | None:
    a, h = tags.get("amenity"), tags.get("healthcare")
    nama = tags.get("name", "")
    if a == "hospital" or h == "hospital":
        return "rumah_sakit"
    if re.search(r"\b(puskesmas|pustu)\b", nama, re.I) or a in ("clinic", "doctors") \
            or h in ("clinic", "centre", "doctor"):
        return "puskesmas_klinik"
    if a == "townhall":
        return "kantor_desa"
    if a == "school":
        return "sekolah"
    if a == "assembly_point" or tags.get("emergency") == "assembly_point":
        return "titik_kumpul"
    return None


def muat_osm(path: Path) -> list[dict]:
    body = json.loads(Path(path).read_text(encoding="utf-8"))
    wilayah = (body.get("_lensa") or {}).get("wilayah")
    out, lihat = [], set()
    for el in body.get("elements", []):
        tags = el.get("tags") or {}
        jenis = klasifikasi(tags)
        lat = el.get("lat") if "lat" in el else (el.get("center") or {}).get("lat")
        lon = el.get("lon") if "lon" in el else (el.get("center") or {}).get("lon")
        if jenis is None or lat is None or lon is None:
            continue
        oid = f"{el['type']}/{el['id']}"
        if oid in lihat:
            continue
        lihat.add(oid)
        out.append({"osm_id": oid, "jenis": jenis, "nama": tags.get("name") or None,
                    "lat": float(lat), "lon": float(lon), "wilayah": wilayah,
                    "osm_url": f"https://www.openstreetmap.org/{oid}"})
    return out


def siapkan_tabel(con: sqlite3.Connection) -> None:
    con.execute("""CREATE TABLE IF NOT EXISTS fasilitas (
        osm_id TEXT PRIMARY KEY, jenis TEXT, nama TEXT, lat REAL, lon REAL, wilayah TEXT, osm_url TEXT,
        sumber TEXT DEFAULT 'OpenStreetMap', lisensi TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS fasilitas_zona (
        osm_id TEXT, lapisan TEXT, status TEXT, kelas TEXT, keterangan TEXT, terpotong INTEGER,
        diperiksa_at TEXT, sumber TEXT, PRIMARY KEY (osm_id, lapisan))""")


def simpan_osm(con: sqlite3.Connection, daftar: list[dict]) -> int:
    siapkan_tabel(con)
    for f in daftar:
        con.execute("""INSERT OR REPLACE INTO fasilitas (osm_id, jenis, nama, lat, lon, wilayah, osm_url, lisensi)
            VALUES (?,?,?,?,?,?,?,?)""", (f["osm_id"], f["jenis"], f["nama"], f["lat"], f["lon"],
                                           f["wilayah"], f["osm_url"], LISENSI))
    con.commit()
    return len(daftar)


def cocokkan_zona(con: sqlite3.Connection, fetcher: Fetcher, *, jenis=JENIS_KESEHATAN,
                  pusat: tuple[float, float] | None = None, radius_km: float | None = None,
                  maks: int | None = None, ulang_gagal: bool = False) -> dict:
    """GetFeatureInfo ZKGT sekali per fasilitas kesehatan; hasil disimpan. Yang sudah dicek dilewati."""
    siapkan_tabel(con)
    pil = [j for j in jenis if j in JENIS_KESEHATAN]
    if not pil:
        raise ValueError("hanya fasilitas kesehatan yang dicocokkan dengan zona (batasi permintaan WMS)")
    rows = con.execute(f"SELECT osm_id, lat, lon FROM fasilitas WHERE jenis IN ({','.join('?'*len(pil))})",
                       pil).fetchall()
    if pusat and radius_km:
        rows = [r for r in rows if haversine_km(pusat[0], pusat[1], r[1], r[2]) <= radius_km]
    ada = {r[0]: r[1] for r in con.execute("SELECT osm_id, status FROM fasilitas_zona WHERE lapisan=?",
                                           (LAPISAN_ZONA,))}
    ringkas = Counter()
    n = 0
    for oid, lat, lon in rows:
        if oid in ada and not (ulang_gagal and ada[oid] == "tidak_dapat_diperiksa"):
            ringkas["dilewati"] += 1
            continue
        if maks is not None and n >= maks:
            break
        n += 1
        try:
            lat_v, lon_v = validasi(lat, lon)
            http, body = fetcher(WMS_PATH, params_featureinfo(LAPISAN_ZONA, lat_v, lon_v))
            status, zona = ringkas_fitur(LAPISAN_ZONA, body) if http == 200 else ("tidak_dapat_diperiksa", [])
        except Exception:
            status, zona = "tidak_dapat_diperiksa", []
        kelas = ket = None
        terpotong = 0
        if zona:
            t = {x["label"]: x for x in zona[0]["tampil"]}
            kelas = (t.get("Kelas zona") or {}).get("nilai")
            ket = (t.get("Keterangan") or {}).get("nilai")
            terpotong = int(bool((t.get("Keterangan") or {}).get("terpotong")))
        con.execute("INSERT OR REPLACE INTO fasilitas_zona VALUES (?,?,?,?,?,?,?,?)",
                    (oid, LAPISAN_ZONA, status, kelas, ket, terpotong,
                     datetime.now(timezone.utc).isoformat(), SUMBER_ZONA))
        con.commit()   # tiap hasil langsung tersimpan; tidak menahan kunci saat gerbang API menulis cache
        ringkas[status] += 1
    con.commit()
    return dict(ringkas)


def _zona_item(row) -> dict:
    if row is None or row[0] is None:
        return {"status": "belum_dicocokkan"}
    status, kelas, ket, terpotong, at = row
    if status == "ada_zona":
        return {"status": status, "lapisan": "Zona Kerentanan Gerakan Tanah", "kelas": kelas,
                "keterangan": ket, "terpotong": bool(terpotong), "diperiksa_at": at,
                "sumber": SUMBER_ZONA}
    if status == "tidak_ada_zona":
        return {"status": status, "lapisan": "Zona Kerentanan Gerakan Tanah", "diperiksa_at": at,
                "sumber": SUMBER_ZONA,
                "catatan": "Titik ini tidak berada di dalam zona pada lapisan ini."}
    return {"status": "tidak_dapat_diperiksa", "diperiksa_at": at}


def fasilitas_sekitar(lat, lon, radius_km: float = 5, jenis=None, con: sqlite3.Connection | None = None,
                      batas: int = 100) -> dict:
    lat, lon = validasi(lat, lon)
    radius_km = float(radius_km)
    if not 0 < radius_km <= 50:
        raise ValueError("radius_km harus di antara 0 dan 50")
    if isinstance(jenis, str):
        jenis = [x for x in re.split(r"[,\s]+", jenis) if x]
    if jenis:
        salah = [j for j in jenis if j not in JENIS]
        if salah:
            raise ValueError(f"jenis tidak dikenal: {salah}")
    c = con or sqlite3.connect(DB_PATH)
    siapkan_tabel(c)
    q = """SELECT f.osm_id, f.jenis, f.nama, f.lat, f.lon, f.osm_url, z.status, z.kelas, z.keterangan,
                  z.terpotong, z.diperiksa_at FROM fasilitas f LEFT JOIN fasilitas_zona z
                  ON z.osm_id=f.osm_id AND z.lapisan=?"""
    hasil = []
    for (oid, j, nama, flat, flon, url, st, kelas, ket, tp, at) in c.execute(q, (LAPISAN_ZONA,)):
        if jenis and j not in jenis:
            continue
        d = haversine_km(lat, lon, flat, flon)
        if d > radius_km:
            continue
        item = {"osm_id": oid, "jenis": j, "nama": nama, "lat": flat, "lon": flon, "jarak_km": round(d, 2),
                "osm_url": url, "zona": _zona_item((st, kelas, ket, tp, at) if st else None)}
        if j == "titik_kumpul":
            item["label"] = LABEL_KUMPUL
        hasil.append(item)
    hasil.sort(key=lambda h: h["jarak_km"])
    return {"lat": lat, "lon": lon, "radius_km": radius_km, "jumlah": len(hasil), "hasil": hasil[:batas],
            "label": LABEL_OSM, "lisensi": LISENSI, "sumber_zona": SUMBER_ZONA, "turunan": True,
            "catatan": ("Jarak dihitung Lensa (garis lurus). Kelas zona dikutip dari PVMBG; "
                        "zona hanya dicocokkan untuk rumah sakit dan puskesmas/klinik. " + CATATAN_BPBD)}


def ringkasan_zona(hasil: list[dict]) -> list[str]:
    """Hitungan deskriptif, mis. '3 puskesmas/klinik berada di Zona Kerentanan Gerakan Tanah kelas Menengah'."""
    hitung = Counter()
    for h in hasil:
        z = h["zona"]
        if h["jenis"] in JENIS_KESEHATAN and z["status"] == "ada_zona" and z.get("kelas"):
            hitung[(h["jenis"], z["kelas"])] += 1
    return [f"{n} {NAMA_JENIS[j]} berada di Zona Kerentanan Gerakan Tanah kelas {kelas} (resmi PVMBG)"
            for (j, kelas), n in sorted(hitung.items(), key=lambda x: (x[0][0], x[0][1]))]


def _aman_csv(v):
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


KOLOM_CSV = ["nama", "jenis", "jarak_km", "lat", "lon", "kelas_zona_gerakan_tanah", "status_zona",
             "diperiksa_at", "osm_url", "sumber_zona", "sumber_fasilitas", "catatan"]


def daftar_csv(hasil: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(KOLOM_CSV)
    for h in hasil["hasil"]:
        z = h["zona"]
        w.writerow([_aman_csv(x) for x in [
            h["nama"] or "(tanpa nama di OSM)", NAMA_JENIS[h["jenis"]], h["jarak_km"], h["lat"], h["lon"],
            z.get("kelas"), z["status"], z.get("diperiksa_at"), h["osm_url"],
            SUMBER_ZONA if z["status"] in ("ada_zona", "tidak_ada_zona") else "",
            "OpenStreetMap (ODbL)", LABEL_OSM]])
    return buf.getvalue()


def data_daftar_fasilitas(lat, lon, radius_km: float = 5, jenis=None, con=None,
                          nama_tempat: str | None = None, sekarang: datetime | None = None) -> dict:
    """Bahan Daftar Fasilitas untuk BPBD (cetak + CSV)."""
    f = fasilitas_sekitar(lat, lon, radius_km, jenis, con)
    sekarang = sekarang or datetime.now(timezone.utc)
    return {**f, "nama_tempat": nama_tempat, "tanggal_cetak": sekarang.isoformat(),
            "ringkasan": ringkasan_zona(f["hasil"]),
            "kalimat_wajib": ["Cek MAGMA untuk informasi terkini.",
                              "Daftar ini bukan peringatan resmi PVMBG.", CATATAN_BPBD, LABEL_OSM],
            "sumber": "MAGMA Indonesia, PVMBG (kelas zona); OpenStreetMap (fasilitas)",
            "csv_kolom": KOLOM_CSV}


if __name__ == "__main__":
    import sys

    from lensa.gateway import Gateway
    perintah = sys.argv[1] if len(sys.argv) > 1 else ""
    c = sqlite3.connect(DB_PATH)
    if perintah == "muat":          # python -m lensa.fasilitas muat garut
        print("fasilitas tersimpan:", simpan_osm(c, muat_osm(OSM_DIR / f"raw_{sys.argv[2]}.json")))
    elif perintah == "cocokkan":    # python -m lensa.fasilitas cocokkan -7.47 107.70 15 [maks]
        gw = Gateway()
        pusat, radius = (float(sys.argv[2]), float(sys.argv[3])), float(sys.argv[4])
        maks = int(sys.argv[5]) if len(sys.argv) > 5 else None
        print(cocokkan_zona(c, lambda p, q: gw.get(p, q, auth=False, max_age_s=CACHE_WMS_S),
                            pusat=pusat, radius_km=radius, maks=maks))
    else:
        print(__doc__)
