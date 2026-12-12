from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from .. import config
from ..gateway import GatewayError
from ..normalize import envelope
from ..services.terdekat import nearest_volcano_recommendation
from ..wms import (
    LAYER_GA_REK,
    LAYER_KRB_GA,
    LAYER_ZKGT,
    feature_info,
    prakiraan_layer,
)

router = APIRouter(tags=["zona"])


class PointIn(BaseModel):
    lat: float = Field(..., ge=-90, le=90, description="Lintang")
    lon: float = Field(..., ge=-180, le=180, description="Bujur")


async def _collect(layers: list[str], lat: float, lon: float) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for layer in layers:
        try:
            info = await feature_info(layer, lat, lon)
            results.append(info)
        except GatewayError as exc:
            results.append(
                {
                    "layer": layer,
                    "attributes": [],
                    "hit": False,
                    "fetched_at": None,
                    "is_stale": True,
                    "error": exc.message,
                }
            )
    return results


def _envelope_data(results: list[dict[str, Any]]) -> dict[str, Any]:
    fetched = [item["fetched_at"] for item in results if item.get("fetched_at")]
    return {
        "fetched_at": max(fetched) if fetched else time.time(),
        "is_stale": any(item.get("is_stale") for item in results)
        or any(item.get("error") for item in results),
    }


@router.post("/api/cek-titik")
async def cek_titik(body: PointIn) -> dict[str, Any]:
    layers = [LAYER_GA_REK, LAYER_KRB_GA]
    zona = await _collect(layers, body.lat, body.lon)
    nearest = await nearest_volcano_recommendation(body.lat, body.lon)
    timing = _envelope_data(zona)
    data = {
        "titik": {"lat": body.lat, "lon": body.lon},
        "zona_resmi": zona,
        "gunung_terdekat": nearest,
        "catatan": (
            "Atribut zona dikutip apa adanya dari layer resmi PVMBG. Lensa tidak "
            "menyimpulkan aman atau tidak aman; bandingkan dengan teks rekomendasi resmi."
        ),
    }
    return envelope(
        data,
        fetched_at=timing["fetched_at"],
        is_stale=timing["is_stale"],
        extra_meta={"catatan_turunan": "Atribut zona bukan kesimpulan Lensa."},
    )


@router.post("/api/zona-resmi")
async def zona_resmi(body: PointIn) -> dict[str, Any]:
    layer_prakiraan = prakiraan_layer()
    layers = [LAYER_ZKGT, layer_prakiraan]
    zona = await _collect(layers, body.lat, body.lon)
    timing = _envelope_data(zona)
    data = {
        "titik": {"lat": body.lat, "lon": body.lon},
        "prakiraan_layer": layer_prakiraan,
        "zona_resmi": zona,
        "catatan": (
            "Kelas ZKGT dan prakiraan adalah produk resmi PVMBG, ditampilkan apa adanya."
        ),
    }
    return envelope(
        data,
        fetched_at=timing["fetched_at"],
        is_stale=timing["is_stale"],
        extra_meta={"sumber_prakiraan": config.SOURCE},
    )
