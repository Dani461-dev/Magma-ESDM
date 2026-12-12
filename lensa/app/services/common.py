from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

UTC = timezone.utc


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def age_seconds(ts: str | None, now: datetime | None = None) -> int | None:
    dt = parse_iso(ts)
    if not dt:
        return None
    now = (now or datetime.now(UTC)).astimezone(UTC)
    return max(0, int((now - dt).total_seconds()))


def meta(source_url: str | None, fetched_at: str | None, published_at: str | None = None, *, stale: bool = False, turunan: bool = False, catatan: str | None = None) -> dict[str, Any]:
    m = {
        "sumber": source_url,
        "diterbitkan": published_at,
        "diambil": fetched_at,
        "kedaluwarsa": stale,
    }
    if turunan:
        m["turunan"] = True
    if catatan:
        m["catatan"] = catatan
    return m


def json_loads_maybe(value: Any, default: Any):
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except Exception:
        return default
