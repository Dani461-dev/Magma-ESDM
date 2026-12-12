from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from ..normalize import envelope
from ..status import status_payload

router = APIRouter(prefix="/api/status", tags=["status"])


def _payload_meta(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "fetched_at": payload.get("fetched_at"),
        "is_stale": payload.get("is_stale", False),
        "snapshot": payload.get("snapshot", False),
        "verified": payload.get("terverifikasi"),
        "extra_meta": {
            "mode": payload.get("mode"),
            "pesan": payload.get("pesan"),
            "status_terverifikasi": payload.get("terverifikasi"),
        },
    }


@router.get("")
async def all_status() -> dict[str, Any]:
    payload = await status_payload()
    data = {
        "mode": payload["mode"],
        "terverifikasi": payload["terverifikasi"],
        "pesan": payload.get("pesan"),
        "snapshot_label": payload.get("snapshot_label"),
        "ambil_terakhir": payload.get("ambil_terakhir"),
        "umur_detik": payload.get("umur_detik"),
        "ringkasan": payload.get("ringkasan", []),
        "gunung": payload.get("gunung", []),
    }
    return envelope(data, **_payload_meta(payload))


@router.get("/{kode}")
async def one_status(kode: str) -> dict[str, Any]:
    payload = await status_payload()
    target = kode.upper()
    item = next(
        (
            volcano
            for volcano in payload.get("gunung", [])
            if str(volcano.get("kode") or "").upper() == target
        ),
        None,
    )
    if item is None:
        raise HTTPException(status_code=404, detail=f"Gunung api {kode} tidak ditemukan")
    data = {
        **item,
        "mode": payload["mode"],
        "terverifikasi": payload["terverifikasi"],
        "pesan": payload.get("pesan"),
        "snapshot_label": payload.get("snapshot_label"),
    }
    return envelope(data, **_payload_meta(payload))
