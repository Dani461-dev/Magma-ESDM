"""Salin kajian, gazetir desa, dan fasilitas dari arsip tim data (data/snapshot.sqlite) ke DB backend.

Arsip itu dibangun oleh pipeline `lensa/` (kajian dari API gerakan tanah, gazetir Kemendagri,
fasilitas OpenStreetMap beserta pemeriksaan zona). Backend membaca tabelnya sendiri, jadi tanpa
impor ini halaman kajian, cari desa, dan fasilitas kosong.

Isi tidak diubah: teks rekomendasi disalin apa adanya. Koordinat kajian yang ditolak tim data
(di luar Indonesia atau 0,0) tetap kosong; Lensa tidak mengarang koordinat.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import time
from pathlib import Path
from typing import Any

from .. import config, db

log = logging.getLogger(__name__)


def _baca(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _ada_tabel(con: sqlite3.Connection, nama: str) -> bool:
    row = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone()
    return row is not None


def _waktu(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        from datetime import datetime

        return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def impor_kajian(con: sqlite3.Connection) -> int:
    if not _ada_tabel(con, "kajian"):
        return 0
    n = 0
    for row in con.execute("SELECT * FROM kajian"):
        r = dict(row)
        db.upsert_kajian(
            {
                "id": r["id"],
                "judul": r.get("judul"),
                "local_datetime": r.get("iso_datetime") or r.get("tanggal"),
                "iso_datetime": r.get("iso_datetime"),
                "tanggal": r.get("tanggal"),
                "lat": r.get("lat"),
                "lon": r.get("lon"),
                "provinsi": r.get("provinsi"),
                "kabupaten": r.get("kabupaten_kota"),
                "kecamatan": r.get("kecamatan"),
                "deskripsi": r.get("deskripsi_teks"),
                "kerentanan": r.get("kerentanan_teks"),
                "rekomendasi": r.get("rekomendasi_teks"),
                "url": r.get("share_url"),
                "is_relokasi": bool(r.get("lahan_relokasi")),
                "raw": {
                    "kelurahan": r.get("kelurahan"),
                    "pelapor": r.get("pelapor"),
                    "koordinat_catatan": r.get("koordinat_catatan"),
                    "relokasi_bukti": r.get("relokasi_bukti"),
                    "sumber": r.get("sumber"),
                },
            },
            fetched_at=_waktu(r.get("fetched_at")),
        )
        n += 1
    return n


def impor_desa(con: sqlite3.Connection) -> int:
    if not _ada_tabel(con, "gazetir"):
        return 0
    nama = {
        row["kode"]: row["nama"]
        for row in con.execute("SELECT kode, nama FROM gazetir WHERE tingkat != 'desa'")
    }
    rows = [
        {
            "kode": row["kode"],
            "nama": row["nama"],
            "provinsi": nama.get(row["kode_prov"]),
            "kabupaten": nama.get(row["kode_kab"]),
            "kecamatan": nama.get(row["kode_kec"]),
            "lat": row["lat"],
            "lon": row["lon"],
        }
        for row in con.execute(
            "SELECT kode, nama, kode_kec, kode_kab, kode_prov, lat, lon FROM gazetir WHERE tingkat = 'desa'"
        )
    ]
    return db.upsert_desa(rows)


def impor_fasilitas(con: sqlite3.Connection) -> int:
    if not _ada_tabel(con, "fasilitas"):
        return 0
    zona: dict[str, dict[str, Any]] = {}
    if _ada_tabel(con, "fasilitas_zona"):
        for row in con.execute("SELECT * FROM fasilitas_zona"):
            zona[row["osm_id"]] = dict(row)
    rows = []
    for row in con.execute("SELECT * FROM fasilitas"):
        z = zona.get(row["osm_id"])
        rows.append(
            {
                "id": row["osm_id"],
                "osm_id": row["osm_id"],
                "jenis": row["jenis"],
                "nama": row["nama"],
                "lat": row["lat"],
                "lon": row["lon"],
                "alamat": row["wilayah"],
                "zona_layer": z.get("lapisan") if z else None,
                "zona_attrs": {
                    "status": z.get("status"),
                    "kelas": z.get("kelas"),
                    "keterangan": z.get("keterangan"),
                    "sumber": z.get("sumber"),
                }
                if z
                else None,
                "zona_fetched_at": _waktu(z.get("diperiksa_at")) if z else None,
                "sumber": row["sumber"] or "OpenStreetMap",
            }
        )
    return db.replace_fasilitas(rows)


def impor(path: Path | None = None, *, paksa: bool = False) -> dict[str, Any]:
    """Impor tabel yang masih kosong (atau semuanya bila `paksa`). Tidak pernah melempar."""
    path = Path(path or config.VERSI_DB_PATH)
    hasil: dict[str, Any] = {"sumber": str(path), "kajian": None, "desa": None, "fasilitas": None}
    if not path.exists():
        hasil["pesan"] = "Arsip data tidak ditemukan; impor dilewati."
        return hasil
    mulai = time.time()
    con = _baca(path)
    try:
        if paksa or db.count_kajian() == 0:
            hasil["kajian"] = impor_kajian(con)
        if paksa or db.count_desa() == 0:
            hasil["desa"] = impor_desa(con)
        if paksa or db.count_fasilitas() == 0:
            hasil["fasilitas"] = impor_fasilitas(con)
    except sqlite3.Error as exc:
        log.warning("Impor arsip data gagal: %s", exc)
        hasil["pesan"] = f"Impor gagal: {exc}"
    finally:
        con.close()
    hasil["detik"] = round(time.time() - mulai, 2)
    db.set_meta("impor_snapshot", json.dumps(hasil, ensure_ascii=False))
    return hasil
