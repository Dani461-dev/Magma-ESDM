from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ..gateway import gateway
from ._common import ok

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/volcano")
async def volcano_dashboard() -> dict[str, Any]:
    result = await gateway.fetch_json(
        "/api/v2/geohazard-dashboard/gunung-api", ttl=120
    )
    return ok(result)


@router.get("/rektek")
async def rektek() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/geohazard-dashboard/rektek", ttl=300)
    return ok(result)


@router.get("/statistics")
async def statistics() -> dict[str, Any]:
    result = await gateway.fetch_json(
        "/api/v2/geohazard-dashboard/statistics", ttl=120
    )
    return ok(result)
