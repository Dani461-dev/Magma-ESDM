from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ..gateway import gateway
from ..services.cap_parser import parse_cap, parse_feed
from ._common import ok

router = APIRouter(prefix="/api/cap", tags=["cap"])


@router.get("/feed")
async def feed() -> dict[str, Any]:
    result = await gateway.fetch_text(
        "/api/public/cap/feed",
        ttl=30,
        accept="application/atom+xml, application/xml, text/xml",
        public=True,
    )
    entries = parse_feed(result["text"])
    return ok(
        {
            "data": entries,
            "fetched_at": result["fetched_at"],
            "is_stale": result["is_stale"],
        }
    )


@router.get("/ven/{uuid}")
async def ven(uuid: str) -> dict[str, Any]:
    result = await gateway.fetch_text(
        f"/api/public/cap/ven/{uuid}",
        ttl=21600,
        accept="application/xml, text/xml",
        public=True,
    )
    return ok(
        {
            "data": parse_cap(result["text"]),
            "fetched_at": result["fetched_at"],
            "is_stale": result["is_stale"],
        }
    )


@router.get("/vona/latest/{smithsonian_id}")
async def vona_latest(smithsonian_id: str) -> dict[str, Any]:
    result = await gateway.fetch_text(
        f"/api/public/cap/vona/latest/{smithsonian_id}",
        ttl=30,
        accept="application/xml, text/xml",
        public=True,
    )
    return ok(
        {
            "data": parse_cap(result["text"]),
            "fetched_at": result["fetched_at"],
            "is_stale": result["is_stale"],
        }
    )


@router.get("/vona/{notice_number}")
async def vona(notice_number: str) -> dict[str, Any]:
    result = await gateway.fetch_text(
        f"/api/public/cap/vona/{notice_number}",
        ttl=21600,
        accept="application/xml, text/xml",
        public=True,
    )
    return ok(
        {
            "data": parse_cap(result["text"]),
            "fetched_at": result["fetched_at"],
            "is_stale": result["is_stale"],
        }
    )
