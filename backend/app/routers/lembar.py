from __future__ import annotations

import datetime as dt
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .. import config
from ..normalize import envelope
from ..services.lembar import data_lembar_desa, data_lembar_perubahan
from ..services.rekomendasi import build_versions
from ..services.var_history import fetch_var_items

router = APIRouter(prefix="/api", tags=["lembar"])

class LembarTitikIn(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    nama: str | None = None
    kabupaten: str | None = None
    radius_kajian_km: float | None = Field(None, gt=0, le=100)
    radius_fasilitas_km: float | None = Field(None, gt=0, le=50)

@router.post("/lembar-desa/titik")
async def lembar_desa_titik(body: LembarTitikIn) -> dict[str, Any]:
    data = await data_lembar_desa(
        body.lat,
        body.lon,
        nama=body.nama,
        kabupaten=body.kabupaten,
        radius_kajian_km=body.radius_kajian_km or config.KAJIAN_RADIUS_DEFAULT_KM,
        radius_fasilitas_km=body.radius_fasilitas_km or 5.0,
        base_url=config.PUBLIC_BASE_URL,
    )
    zona = data.get("zona_resmi") or {}
    lapisan = zona.get("lapisan") or []
    fetched = [item.get("diambil") for item in lapisan if item.get("diambil")]
    return envelope(
        data,
        fetched_at=max(fetched) if fetched else None,
        is_stale=any(item.get("is_stale") for item in lapisan),
        derived=True,
        extra_meta={
            "label": "Informasi turunan Lensa untuk titik ini, bukan informasi resmi PVMBG.",
        },
    )

@router.get("/lembar-perubahan/{kode}")
async def lembar_perubahan(
    kode: str,
    start_date: str | None = None,
    end_date: str | None = None,
    max_pages: int = Query(3, ge=1, le=25),
) -> dict[str, Any]:
    today = dt.date.today()
    start = start_date or (today - dt.timedelta(days=180)).isoformat()
    end = end_date or (today - dt.timedelta(days=1)).isoformat()
    result = await fetch_var_items(kode, start, end, max_pages)
    versions = build_versions(result["items"], fallback_code=kode)
    nama = versions[0].get("nama") if versions else None
    data = data_lembar_perubahan(
        kode,
        versions,
        nama_gunung=nama,
        base_url=config.PUBLIC_BASE_URL,
    )
    return envelope(
        data,
        fetched_at=result["fetched_at"],
        is_stale=result["is_stale"],
        derived=True,
        extra_meta={"label_turunan": config.DERIVED_LABEL},
    )
