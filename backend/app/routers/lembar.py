from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .. import config
from ..normalize import envelope, iso
from ..services.fasilitas import list_near
from ..services.kajian import kajian_sekitar
from ..services.rekomendasi import build_versions, diff_text
from ..services.terdekat import nearest_volcano_recommendation
from ..services.var_history import fetch_var_items
from ..wms import LAYER_GA_REK, LAYER_ZKGT, feature_info, prakiraan_layer
from .cek_titik import _collect

router = APIRouter(prefix="/api", tags=["lembar"])


class LembarTitikIn(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    nama: str | None = None


@router.post("/lembar-desa/titik")
async def lembar_desa_titik(body: LembarTitikIn) -> dict[str, Any]:
    layers = [LAYER_ZKGT, prakiraan_layer(), LAYER_GA_REK]
    zona = await _collect(layers, body.lat, body.lon)
    nearest = await nearest_volcano_recommendation(body.lat, body.lon)
    kajian = kajian_sekitar(body.lat, body.lon, config.KAJIAN_RADIUS_DEFAULT_KM)
    fasilitas = list_near(body.lat, body.lon, config.KAJIAN_RADIUS_DEFAULT_KM)

    fetched = [item["fetched_at"] for item in zona if item.get("fetched_at")]
    data = {
        "nama": body.nama or "Titik dipilih",
        "titik": {"lat": body.lat, "lon": body.lon},
        "zona_resmi": zona,
        "gunung_terdekat": nearest,
        "kajian_sekitar": kajian,
        "fasilitas_sekitar": fasilitas,
        "label_fasilitas": config.FACILITY_SOURCE_LABEL,
        "dicetak_pada": iso(time.time()),
        "qr_url": f"{config.PUBLIC_BASE_URL}/#/lembar-desa",
        "sumber": config.SOURCE,
        "disclaimer": config.DISCLAIMER,
        "catatan": (
            "Lembar ini bukan peringatan resmi PVMBG. Zona dan rekomendasi dikutip apa "
            "adanya; tidak ada kesimpulan aman/tidak aman. Cek MAGMA untuk informasi terkini."
        ),
        "catatan_privasi": (
            "Koordinat hanya dipakai untuk menyusun lembar ini dan tidak disimpan di "
            "database atau URL."
        ),
    }
    return envelope(
        data,
        fetched_at=max(fetched) if fetched else None,
        is_stale=any(item.get("is_stale") for item in zona),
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
    import datetime as dt

    today = dt.date.today()
    start = start_date or (today - dt.timedelta(days=180)).isoformat()
    end = end_date or (today - dt.timedelta(days=1)).isoformat()
    result = await fetch_var_items(kode, start, end, max_pages)
    versions = build_versions(result["items"], fallback_code=kode)
    if not versions:
        raise HTTPException(
            status_code=404, detail="Belum ada versi rekomendasi untuk gunung ini"
        )

    latest = versions[-1]
    previous = versions[-2] if len(versions) > 1 else None
    diff = (
        diff_text(previous["teks"], latest["teks"])
        if previous
        else {"berubah": False, "kemiripan": 1.0, "ditambahkan": [], "dihapus": []}
    )
    data = {
        "kode": kode.upper(),
        "nama": latest.get("nama"),
        "versi_lama": previous,
        "versi_baru": latest,
        "diff": diff,
        "dicetak_pada": iso(time.time()),
        "qr_url": f"{config.PUBLIC_BASE_URL}/#/jejak?code={kode.upper()}",
        "sumber": config.SOURCE,
        "disclaimer": config.DISCLAIMER,
        "catatan": "Cek MAGMA untuk status dan rekomendasi terkini.",
    }
    return envelope(
        data,
        fetched_at=result["fetched_at"],
        is_stale=result["is_stale"],
        derived=True,
        extra_meta={"label_turunan": config.DERIVED_LABEL},
    )
