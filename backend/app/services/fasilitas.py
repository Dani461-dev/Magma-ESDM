from __future__ import annotations

import csv
import io
import sqlite3
from pathlib import Path
from typing import Any

from .. import config, db
from .kajian import haversine_km


def all_facilities() -> list[dict[str, Any]]:
    rows = db.list_fasilitas()
    if rows:
        return rows
    snapshot = Path(config.DATA_DIR) / "snapshot.sqlite"
    if not snapshot.exists():
        return []
    con = sqlite3.connect(f"file:{snapshot}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in con.execute("SELECT * FROM fasilitas")]
    finally:
        con.close()


def list_near(
    lat: float,
    lon: float,
    radius_km: float,
    jenis: str | None = None,
    limit: int = 300,
) -> list[dict[str, Any]]:
    wanted = {part.strip().lower() for part in (jenis or "").split(",") if part.strip()}
    result: list[dict[str, Any]] = []
    for row in db.list_fasilitas():
        item_lat, item_lon = row.get("lat"), row.get("lon")
        if item_lat is None or item_lon is None:
            continue
        if wanted and str(row.get("jenis") or "").lower() not in wanted:
            continue
        distance = haversine_km(lat, lon, float(item_lat), float(item_lon))
        if distance > radius_km:
            continue
        result.append({**row, "jarak_km": distance})
    result.sort(key=lambda item: item["jarak_km"])
    return result[:limit]


NAMA_PETA = {"pmbgi:zkgt_indonesia": "Zona kerentanan gerakan tanah (PVMBG)"}


def zona_fasilitas(row: dict[str, Any]) -> dict[str, Any]:
    """Kelas zona resmi di lokasi fasilitas, dikutip apa adanya dari pemeriksaan tim data."""
    attrs = row.get("zona_attrs")
    if isinstance(attrs, str):
        try:
            import json

            attrs = json.loads(attrs)
        except ValueError:
            attrs = None
    attrs = attrs if isinstance(attrs, dict) else {}
    status = attrs.get("status")
    if not row.get("zona_layer") or not status:
        teks = "belum diperiksa"
    elif status == "ada_zona":
        teks = attrs.get("kelas") or "ada zona, kelas tidak tercantum"
    elif status == "tidak_dapat_diperiksa":
        teks = "belum bisa diperiksa"
    else:
        teks = "di luar zona pada peta"
    return {
        "peta": NAMA_PETA.get(str(row.get("zona_layer") or ""), row.get("zona_layer")),
        "kelas": teks,
        "keterangan": attrs.get("keterangan"),
    }


def to_csv(rows: list[dict[str, Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["nama", "jenis", "jarak_km", "lat", "lon", "wilayah", "peta_zona_resmi", "kelas_zona_resmi",
         "keterangan_zona_resmi", "osm_id", "sumber"]
    )
    for row in rows:
        z = zona_fasilitas(row)
        writer.writerow(
            [
                row.get("nama"),
                row.get("jenis"),
                row.get("jarak_km"),
                row.get("lat"),
                row.get("lon"),
                row.get("alamat"),
                z["peta"] or "",
                z["kelas"],
                z["keterangan"] or "",
                row.get("osm_id") or row.get("id"),
                "Fasilitas: OpenStreetMap (ODbL), mungkin tidak lengkap. Zona: MAGMA Indonesia, PVMBG.",
            ]
        )
    return buffer.getvalue()
