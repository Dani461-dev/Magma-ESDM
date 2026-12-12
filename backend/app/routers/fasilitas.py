from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import Response

from .. import config
from ..normalize import envelope
from ..services.fasilitas import list_near, to_csv

router = APIRouter(prefix="/api/fasilitas", tags=["fasilitas"])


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
