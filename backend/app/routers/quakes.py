from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from ..gateway import gateway
from ._common import ok

router = APIRouter(prefix="/api/earthquakes", tags=["earthquakes"])


@router.get("")
async def list_earthquakes(page: int = Query(1, ge=1)) -> dict[str, Any]:
    result = await gateway.fetch_json(
        "/api/v2/earthquake-tsunami", {"page": page}, ttl=300
    )
    return ok(result)


@router.get("/latest")
async def latest_earthquake() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/earthquake-tsunami/latest", ttl=300)
    return ok(result)


@router.get("/filter")
async def filter_earthquakes(
    start_date: str | None = None,
    end_date: str | None = None,
    search: str | None = None,
    page: int = Query(1, ge=1),
) -> dict[str, Any]:
    params: dict[str, Any] = {"page": page}
    for key, value in {
        "start_date": start_date,
        "end_date": end_date,
        "search": search,
    }.items():
        if value:
            params[key] = value
    result = await gateway.fetch_json(
        "/api/v2/earthquake-tsunami/filter", params, ttl=300
    )
    return ok(result)


@router.get("/{earthquake_id}")
async def earthquake_detail(earthquake_id: str) -> dict[str, Any]:
    result = await gateway.fetch_json(
        f"/api/v2/earthquake-tsunami/{earthquake_id}", ttl=3600
    )
    return ok(result)
