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


def to_csv(rows: list[dict[str, Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "nama",
            "jenis",
            "jarak_km",
            "lat",
            "lon",
            "alamat",
            "zona_layer",
            "zona_atribut",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row.get("id"),
                row.get("nama"),
                row.get("jenis"),
                row.get("jarak_km"),
                row.get("lat"),
                row.get("lon"),
                row.get("alamat"),
                row.get("zona_layer"),
                (row.get("zona_attrs") or ""),
            ]
        )
    return buffer.getvalue()
