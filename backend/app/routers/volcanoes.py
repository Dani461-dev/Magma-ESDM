from __future__ import annotations

import datetime as dt
from typing import Any

from fastapi import APIRouter, Query

from .. import config
from ..gateway import GatewayError, gateway
from ..services.parse_var import parse_laporan
from ..services.recommendation import build_jejak
from ..services.riwayat import susun_riwayat
from ._common import merge_status, ok

router = APIRouter(prefix="/api/volcanoes", tags=["volcanoes"])


@router.get("")
async def list_volcanoes() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/volcano/list", ttl=60)
    return ok(result)


@router.get("/status")
async def status() -> dict[str, Any]:
    volcanoes = await gateway.fetch_json("/api/v2/volcano/list", ttl=60)
    status_date = await gateway.fetch_json("/api/v2/volcano/list/status-date", ttl=60)
    merged = merge_status(volcanoes["data"], status_date["data"])
    return ok(
        {
            "data": merged,
            "fetched_at": max(volcanoes["fetched_at"], status_date["fetched_at"]),
            "is_stale": volcanoes["is_stale"] or status_date["is_stale"],
        }
    )


@router.get("/status-date")
async def status_date() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/volcano/list/status-date", ttl=60)
    return ok(result)


@router.get("/status-groups")
async def status_groups() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/volcano/list/status", ttl=60)
    return ok(result)


@router.get("/var/latest")
async def var_latest() -> dict[str, Any]:
    result = await gateway.fetch_json("/api/v2/volcano/var", ttl=300)
    return ok(result)


@router.get("/{code}/var")
async def var_by_volcano(code: str, page: int = Query(1, ge=1)) -> dict[str, Any]:
    result = await gateway.fetch_json(
        f"/api/v2/volcano/var/{code}", {"page": page}, ttl=600
    )
    return ok(result)


@router.get("/{code}/var/filter")
async def var_filter(
    code: str,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = Query(1, ge=1),
) -> dict[str, Any]:
    params = {"code": code, "page": page}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    result = await gateway.fetch_json("/api/v2/volcano/var/filter", params, ttl=600)
    return ok(result)


@router.get("/{code}/jejak")
async def jejak(
    code: str,
    start_date: str | None = None,
    end_date: str | None = None,
    max_pages: int = Query(3, ge=1, le=10),
) -> dict[str, Any]:
    today = dt.date.today()
    end = end_date or today.isoformat()
    start = start_date or (today - dt.timedelta(days=30)).isoformat()

    async def fetch_page(page_number: int, end_date: str) -> dict[str, Any]:
        return await gateway.fetch_json(
            "/api/v2/volcano/var/filter",
            {"code": code, "start_date": start, "end_date": end_date, "page": page_number},
            ttl=1800,
        )

    effective_end = end
    first_result = None
    last_exc: Exception | None = None
    for back in range(0, 4):
        candidate = (dt.date.fromisoformat(end) - dt.timedelta(days=back)).isoformat()
        try:
            first_result = await fetch_page(1, candidate)
            effective_end = candidate
            break
        except GatewayError as exc:
            last_exc = exc
            # Upstream may reject end_date near "today" (422) until reports settle; step back.
            if "422" not in str(exc) and "400" not in str(exc):
                raise
    if first_result is None:
        raise last_exc or GatewayError(502, "upstream_error", "Gagal mengambil data jejak rekomendasi")

    items: list[dict[str, Any]] = []
    fetched_at = first_result["fetched_at"]
    is_stale = first_result["is_stale"]
    payload = first_result["data"] or {}
    items.extend(payload.get("data") or [])
    last_page = (
        payload.get("last_page")
        or (payload.get("meta") or {}).get("last_page")
        or 1
    )

    for page_number in range(2, min(max_pages, last_page) + 1):
        result = await fetch_page(page_number, effective_end)
        fetched_at = max(fetched_at, result["fetched_at"])
        is_stale = is_stale or result["is_stale"]
        batch = (result["data"] or {}).get("data") or []
        if not batch:
            break
        items.extend(batch)

    jejak_data = build_jejak(items)
    jejak_data["range"] = {"code": code, "startDate": start, "endDate": effective_end}
    # Versi = masa ketika teks sama; arsip panjang + laporan terbaru (lihat services/riwayat.py).
    jejak_data["riwayat"] = susun_riwayat(code, list(reversed(jejak_data["versions"])))
    jejak_data["label"] = config.DERIVED_LABEL
    return ok(
        {
            "data": jejak_data,
            "fetched_at": fetched_at or None,
            "is_stale": is_stale,
        },
        derived=True,
    )


@router.get("/{code}/var/{noticenumber}")
async def var_single(code: str, noticenumber: str) -> dict[str, Any]:
    result = await gateway.fetch_json(
        f"/api/v2/volcano/var/{code}/{noticenumber}", ttl=3600
    )
    payload = result["data"] or {}
    laporan = payload.get("laporan_terakhir") or {}
    data = {
        "volcano": payload.get("gunung_api"),
        "report": laporan,
        "url": payload.get("url"),
        "share": payload.get("share"),
        "derived": {
            **parse_laporan(laporan),
            "label": config.DERIVED_LABEL,
        },
    }
    return ok(
        {
            "data": data,
            "fetched_at": result["fetched_at"],
            "is_stale": result["is_stale"],
        },
        derived=True,
    )
