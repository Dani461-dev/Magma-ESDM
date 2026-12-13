from __future__ import annotations

import re
import time
from typing import Any

from fastapi import APIRouter

from .. import db
from ..gateway import gateway
from ..normalize import envelope, iso
from ..status import status_payload

router = APIRouter(prefix="/api", tags=["kesesuaian"])


def _norm(name: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


@router.get("/kesesuaian")
async def kesesuaian() -> dict[str, Any]:
    try:
        payload = await status_payload(force=True)
        fresh = await gateway.fetch_json(
            "/api/v2/volcano/list/status-date", ttl=0
        )
        groups = (fresh["data"] or {}).get("latest") or []
        lookup: dict[str, str] = {}
        for group in groups:
            for item in group.get("daftar_gunungapi") or []:
                name = item.get("name") if isinstance(item, dict) else str(item)
                lookup[_norm(name)] = group.get("status")

        volcanoes = payload.get("gunung", [])
        total = len(volcanoes)
        matched = 0
        detail: list[dict[str, Any]] = []
        baris: list[dict[str, Any]] = []
        for volcano in volcanoes:
            expected = lookup.get(_norm(volcano.get("nama")))
            actual = volcano.get("statusText")
            baris.append(
                {
                    "kode": volcano.get("kode"),
                    "nama": volcano.get("nama"),
                    "tampil": actual,
                    "sumber_api": expected,
                    "cocok": bool(expected and actual and expected == actual),
                }
            )
            if expected and actual and expected == actual:
                matched += 1
            elif expected or actual:
                detail.append(
                    {
                        "kode": volcano.get("kode"),
                        "nama": volcano.get("nama"),
                        "tampil": actual,
                        "sumber_api": expected,
                    }
                )
        db.save_kesesuaian(total, matched, detail)
        return envelope(
            {
                "cocok": matched,
                "total": total,
                "diperiksa": iso(time.time()),
                "rincian": detail,
                "baris": baris,
                "mode": payload.get("mode"),
                "catatan": "Perbandingan status tampil dengan respons API MAGMA.",
            },
            fetched_at=payload.get("fetched_at"),
            is_stale=payload.get("is_stale", False),
            verified=payload.get("terverifikasi"),
        )
    except Exception:  # noqa: BLE001
        last = db.latest_kesesuaian()
        if last is None:
            raise
        return envelope(
            {
                "cocok": last["matched"],
                "total": last["total"],
                "diperiksa": iso(last["checked_at"]),
                "rincian": last["detail"],
                "catatan": "Hasil terakhir tersimpan; pembaruan gagal.",
            },
            fetched_at=last["checked_at"],
            is_stale=True,
        )
