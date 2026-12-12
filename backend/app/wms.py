from __future__ import annotations

import datetime as dt
import hashlib
from typing import Any

from . import config, db
from .gateway import gateway

WMS_PATH = "/api/public/geohazard/map-layer/wms"

LAYER_GA_REK = "pmbgi:ga_rek"
LAYER_KRB_GA = "pmbgi:KRB_GA_2023_KSP"
LAYER_ZKGT = "pmbgi:zkgt_indonesia"
LAYER_KRB_GEMPA = "pmbgi:krb_gempa_bumi_indonesia"
LAYER_KRB_TSUNAMI = "pmbgi:krb_tsunami_indonesia"
LAYER_POTENSI_TSUNAMI = "pmbgi:peta_potensi_tsunami_indonesia"


def prakiraan_layer(now: dt.date | None = None) -> str:
    today = now or dt.date.today()
    return f"pmbgi:prakiraan_{today.year}_{today.month}"


def _gfi_params(layer: str, lat: float, lon: float) -> dict[str, str]:
    delta = 0.005  # ~500 m; small enough for the centre pixel to be the point
    bbox = f"{lon - delta},{lat - delta},{lon + delta},{lat + delta}"
    return {
        "service": "WMS",
        "version": "1.1.1",
        "request": "GetFeatureInfo",
        "layers": layer,
        "query_layers": layer,
        "styles": "",
        "srs": "EPSG:4326",
        "bbox": bbox,
        "width": "101",
        "height": "101",
        "x": "50",
        "y": "50",
        "info_format": "application/json",
        "feature_count": "1",
    }


def _cache_key(layer: str, lat: float, lon: float) -> str:
    raw = f"{layer}|{round(lat, 3)}|{round(lon, 3)}"
    return "gfi:" + hashlib.sha256(raw.encode()).hexdigest()


async def feature_info(
    layer: str, lat: float, lon: float, ttl: int | None = None
) -> dict[str, Any]:
    """Get official attributes at a point, quoted as-is.

    Only the feature attributes are cached (never the raw geometry), and the
    point is rounded to 3 decimals / hashed so raw coordinates are not written
    to the database.
    """
    max_age = ttl if ttl is not None else config.AREA_CACHE_TTL
    key = _cache_key(layer, lat, lon)
    cached = db.get_area_cache(key, max_age=max_age)
    if cached:
        attributes = cached["attrs"] if isinstance(cached["attrs"], list) else []
        return {
            "layer": layer,
            "attributes": attributes,
            "hit": bool(attributes),
            "fetched_at": cached["fetched_at"],
            "is_stale": False,
            "cached": True,
        }

    result = await gateway.request_public_json(WMS_PATH, _gfi_params(layer, lat, lon))
    payload = result["data"] if isinstance(result["data"], dict) else {}
    features = payload.get("features") if isinstance(payload, dict) else None
    attributes: list[dict[str, Any]] = []
    for feature in features or []:
        props = feature.get("properties") if isinstance(feature, dict) else None
        if isinstance(props, dict) and props:
            attributes.append(props)

    db.save_area_cache(key, layer, attributes, result["fetched_at"])
    return {
        "layer": layer,
        "attributes": attributes,
        "hit": bool(attributes),
        "fetched_at": result["fetched_at"],
        "is_stale": result["is_stale"],
        "cached": False,
    }


def wms_legend_params(layer: str) -> dict[str, str]:
    return {
        "service": "WMS",
        "version": "1.1.1",
        "request": "GetLegendGraphic",
        "layer": layer,
        "format": "image/png",
    }
