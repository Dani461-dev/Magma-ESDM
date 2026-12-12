from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ..gateway import gateway
from ._common import ok

router = APIRouter(prefix="/api/areas", tags=["areas"])


@router.get("/provinces")
async def provinces() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/area/provinces", ttl=86400)
    return ok(result)


@router.get("/provinces/{province_id}/cities")
async def cities(province_id: str) -> dict[str, Any]:
    result = await gateway.fetch_json(
        f"/api/v2/area/provinces/{province_id}/cities", ttl=86400
    )
    return ok(result)


@router.get("/cities/{city_id}/districts")
async def districts(city_id: str) -> dict[str, Any]:
    result = await gateway.fetch_json(
        f"/api/v2/area/cities/{city_id}/districts", ttl=86400
    )
    return ok(result)
