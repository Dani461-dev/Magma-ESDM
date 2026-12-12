from __future__ import annotations

import datetime as dt
from typing import Any

from ..gateway import GatewayError, gateway


async def fetch_var_items(
    code: str,
    start_date: str,
    end_date: str,
    max_pages: int = 3,
) -> dict[str, Any]:
    """Fetch VAR reports for a volcano over a date range.

    Upstream rejects `end_date` equal to "today" with HTTP 422 until the day's
    report settles; retry once with the previous day.
    """

    async def fetch_page(page_number: int, end: str) -> dict[str, Any]:
        return await gateway.fetch_json(
            "/api/v2/volcano/var/filter",
            {"code": code, "start_date": start_date, "end_date": end, "page": page_number},
            ttl=1800,
        )

    effective_end = end_date
    first = None
    last_exc: Exception | None = None
    for back in range(0, 4):
        candidate = (dt.date.fromisoformat(end_date) - dt.timedelta(days=back)).isoformat()
        try:
            first = await fetch_page(1, candidate)
            effective_end = candidate
            break
        except GatewayError as exc:
            last_exc = exc
            if "422" not in str(exc) and "400" not in str(exc):
                raise
    if first is None:
        raise last_exc or GatewayError(502, "upstream_error", "Gagal mengambil laporan VAR")

    first_payload = first["data"] or {}
    items: list[dict[str, Any]] = list(first_payload.get("data") or [])
    fetched_at = first["fetched_at"]
    is_stale = first["is_stale"]
    # var/filter uses top-level Laravel pagination; ground-movement nests it under meta.
    last_page = (
        first_payload.get("last_page")
        or (first_payload.get("meta") or {}).get("last_page")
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

    return {
        "items": items,
        "fetched_at": fetched_at,
        "is_stale": is_stale,
        "start_date": start_date,
        "end_date": effective_end,
        "requested_end_date": end_date,
    }
