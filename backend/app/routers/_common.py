from __future__ import annotations

import re
from typing import Any

from ..normalize import envelope


def ok(result: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    return envelope(
        result.get("data"),
        fetched_at=result.get("fetched_at"),
        is_stale=bool(result.get("is_stale")),
        **kwargs,
    )


def _norm(name: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


def merge_status(
    volcanoes: list[dict[str, Any]], status_date: dict[str, Any]
) -> dict[str, Any]:
    groups = status_date.get("latest") if isinstance(status_date, dict) else None
    lookup: dict[str, dict[str, Any]] = {}
    for group in groups or []:
        for item in group.get("daftar_gunungapi") or []:
            if isinstance(item, dict):
                name = item.get("name")
                date = item.get("date")
            else:
                name = str(item)
                date = None
            lookup[_norm(name)] = {
                "level": group.get("level"),
                "statusText": group.get("status"),
                "date": date,
            }

    merged: list[dict[str, Any]] = []
    for volcano in volcanoes or []:
        if not isinstance(volcano, dict):
            continue
        info = lookup.get(_norm(volcano.get("ga_nama_gapi")))
        merged.append(
            {
                "code": volcano.get("ga_code"),
                "smithsonianId": volcano.get("smithsonian_id"),
                "name": volcano.get("ga_nama_gapi"),
                "province": volcano.get("ga_prov_gapi"),
                "kabupaten": volcano.get("ga_kab_gapi"),
                "koter": volcano.get("ga_koter_gapi"),
                "elevation": volcano.get("ga_elev_gapi"),
                "lon": volcano.get("ga_lon_gapi"),
                "lat": volcano.get("ga_lat_gapi"),
                "levelNumeric": volcano.get("ga_status"),
                "level": (info or {}).get("level"),
                "statusText": (info or {}).get("statusText"),
                "statusDate": (info or {}).get("date"),
                "hasVona": volcano.get("has_vona"),
                "url": volcano.get("url"),
            }
        )
    merged.sort(key=lambda item: (item.get("level") or 99, item.get("name") or ""))
    return {"summary": groups or [], "volcanoes": merged}
