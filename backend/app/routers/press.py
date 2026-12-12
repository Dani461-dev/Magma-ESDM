from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from .. import config
from ..gateway import gateway
from ._common import ok

router = APIRouter(tags=["press"])


def _unwrap_highlights(payload: dict[str, Any]) -> dict[str, Any]:
    data = dict(payload or {})
    volcano = data.get("gunung_api")
    if isinstance(volcano, dict) and "original" in volcano:
        data["gunung_api"] = volcano.get("original")
    return data


@router.get("/api/highlights")
async def highlights() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/home/esdm", ttl=120)
    return ok(
        {
            "data": _unwrap_highlights(result["data"]),
            "fetched_at": result["fetched_at"],
            "is_stale": result["is_stale"],
        }
    )


@router.get("/api/press-releases")
async def press_releases(page: int = Query(1, ge=1)) -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/press-release", {"page": page}, ttl=600)
    return ok(result)


@router.get("/api/press-releases/{route}")
async def press_release(route: str) -> dict[str, Any]:
    result = await gateway.fetch_json(f"/api/v2/press-release/{route}", ttl=600)
    return ok(result)
