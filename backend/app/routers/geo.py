from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Query, Request, Response

from .. import config
from ..gateway import GatewayError, gateway
from ..normalize import envelope, iso

router = APIRouter(prefix="/api/geo", tags=["geo"])


@router.get("/layers")
async def layers() -> dict[str, Any]:
    result = await gateway.fetch_text(
        "/api/public/geohazard/map-layer/layers",
        ttl=86400,
        accept="application/json",
        public=True,
    )
    try:
        data = json.loads(result["text"])
    except ValueError:
        data = {"raw": result["text"]}
    return envelope(data, fetched_at=result["fetched_at"], is_stale=result["is_stale"])


@router.get("/my-location")
async def my_location(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
) -> dict[str, Any]:
    result = await gateway.fetch_text(
        "/api/public/geohazard/my-location",
        {"lat": lat, "lng": lng},
        ttl=3600,
        accept="application/json",
        public=True,
    )
    try:
        data = json.loads(result["text"])
    except ValueError as exc:
        raise GatewayError(502, "bad_upstream", "Respons my-location bukan JSON.") from exc
    return envelope(data, fetched_at=result["fetched_at"], is_stale=result["is_stale"])


@router.get("/wms")
async def wms(request: Request) -> Response:
    params = dict(request.query_params)
    result = await gateway.fetch_wms(params)
    headers = {
        "Cache-Control": "public, max-age=3600",
        "X-Data-Source": config.SOURCE,
        "X-Data-Fetched-At": iso(result["fetched_at"]) or "",
        "X-Data-Stale": "true" if result["is_stale"] else "false",
        "X-Disclaimer": config.DISCLAIMER,
    }
    if result.get("error"):
        headers["X-Data-Error"] = str(result["error"])[:120]
    return Response(
        content=result["content"],
        media_type=result.get("content_type") or "application/octet-stream",
        headers=headers,
    )
