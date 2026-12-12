from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from ..gateway import gateway
from ._common import ok

router = APIRouter(prefix="/api/ground-movements", tags=["ground-movements"])


@router.get("")
async def list_ground(page: int = Query(1, ge=1)) -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/ground-movement", {"page": page}, ttl=300)
    return ok(result)


@router.get("/latest")
async def latest_ground() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/ground-movement/latest", ttl=300)
    return ok(result)


@router.get("/filter")
async def filter_ground(
    start_date: str | None = None,
    end_date: str | None = None,
    search: str | None = None,
    province_id: str | None = None,
    city_id: str | None = None,
    page: int = Query(1, ge=1),
) -> dict[str, Any]:
    params: dict[str, Any] = {"page": page}
    for key, value in {
        "start_date": start_date,
        "end_date": end_date,
        "search": search,
        "province_id": province_id,
        "city_id": city_id,
    }.items():
        if value:
            params[key] = value
    result = await gateway.fetch_json("/api/v2/ground-movement/filter", params, ttl=300)
    return ok(result)


@router.get("/{movement_id}")
async def ground_detail(movement_id: str) -> dict[str, Any]:
    result = await gateway.fetch_json(
        f"/api/v2/ground-movement/{movement_id}", ttl=3600
    )
    return ok(result)
