from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .. import config
from ..normalize import envelope
from ..services.fasilitas import all_facilities, list_near, to_csv

router = APIRouter(prefix="/api/fasilitas", tags=["fasilitas"])


@router.get("/peta")
async def fasilitas_peta(
    jenis: str | None = None,
    min_lat: float | None = Query(None, ge=-90, le=90),
    max_lat: float | None = Query(None, ge=-90, le=90),
    min_lon: float | None = Query(None, ge=-180, le=180),
    max_lon: float | None = Query(None, ge=-180, le=180),
    limit: int = Query(3000, ge=1, le=5000),
) -> dict[str, Any]:
    """Titik fasilitas untuk layer peta (read-only, dari DB aktif/snapshot)."""
    wanted = {
        part.strip().lower() for part in (jenis or "").split(",") if part.strip()
    }
    rows: list[dict[str, Any]] = []
    for row in all_facilities():
        item_lat, item_lon = row.get("lat"), row.get("lon")
        if item_lat is None or item_lon is None:
            continue
        item_lat, item_lon = float(item_lat), float(item_lon)
        if wanted and str(row.get("jenis") or "").lower() not in wanted:
            continue
        if min_lat is not None and item_lat < min_lat:
            continue
        if max_lat is not None and item_lat > max_lat:
            continue
        if min_lon is not None and item_lon < min_lon:
            continue
        if max_lon is not None and item_lon > max_lon:
            continue
        rows.append(
            {
                "id": row.get("id"),
                "osm_id": row.get("osm_id"),
                "jenis": row.get("jenis"),
                "nama": row.get("nama"),
                "lat": item_lat,
                "lon": item_lon,
                "alamat": row.get("alamat"),
                "zona_layer": row.get("zona_layer"),
                "sumber": row.get("sumber") or "OpenStreetMap",
            }
        )
        if len(rows) >= limit:
            break
    data = {
        "jenis": jenis,
        "jumlah": len(rows),
        "fasilitas": rows,
        "label": config.FACILITY_SOURCE_LABEL,
        "lisensi": "Data © kontributor OpenStreetMap, lisensi ODbL (openstreetmap.org/copyright)",
    }
    if not rows:
        data["pesan"] = (
            "Belum ada data fasilitas tersimpan. Jalankan scripts/fetch_osm_facilities.py (sekali)."
        )
    return envelope(
        data,
        source_label="OpenStreetMap contributors (ODbL)",
        extra_meta={
            "label_fasilitas": config.FACILITY_SOURCE_LABEL,
            "atribusi": "© OpenStreetMap contributors",
        },
    )


@router.get("")
async def fasilitas(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(10, gt=0, le=50),
    jenis: str | None = None,
) -> dict[str, Any]:
    rows = list_near(lat, lon, radius_km, jenis)
    data: dict[str, Any] = {
        "titik": {"lat": lat, "lon": lon},
        "radius_km": radius_km,
        "jenis": jenis,
        "fasilitas": rows,
        "label": config.FACILITY_SOURCE_LABEL,
    }
    if not rows:
        data["pesan"] = (
            "Belum ada data fasilitas tersimpan untuk area ini. "
            "Jalankan scripts/fetch_osm_facilities.py (sekali) untuk menarik dari OpenStreetMap."
        )
    return envelope(
        data,
        source_label="OpenStreetMap contributors (ODbL)",
        extra_meta={
            "label_fasilitas": config.FACILITY_SOURCE_LABEL,
            "atribusi": "© OpenStreetMap contributors",
        },
    )


@router.get("/daftar.csv")
async def fasilitas_csv(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(10, gt=0, le=50),
    jenis: str | None = None,
) -> Response:
    rows = list_near(lat, lon, radius_km, jenis)
    csv_text = to_csv(rows)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=daftar-fasilitas-lensa.csv",
            "X-Data-Source": "OpenStreetMap contributors (ODbL)",
            "X-Data-Label": config.FACILITY_SOURCE_LABEL,
        },
    )


class DaftarCsvIn(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(10, gt=0, le=50)
    jenis: str | None = Field(None, max_length=200)


@router.post("/daftar.csv")
async def fasilitas_csv_post(body: DaftarCsvIn) -> Response:
    """Sama dengan GET, tetapi koordinat lewat body agar tidak tercatat di URL/log."""
    return await fasilitas_csv(body.lat, body.lon, body.radius_km, body.jenis)
