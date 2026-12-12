from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from ..config import get_settings
from ..db import connect
from ..schemas import Envelope
from ..services.status import _parse_iso

router = APIRouter(prefix="/meta", tags=["meta"])
UTC = timezone.utc


@router.get("/sources")
def sources():
    settings = get_settings()
    return Envelope(
        data={
            "sumber_resmi": "MAGMA Indonesia, PVMBG – Badan Geologi",
            "magma_base_url": settings.magma_url,
            "catatan": "Aplikasi ini bukan kanal peringatan resmi PVMBG.",
            "endpoint_sumber": [
                "/api/v2/volcano/list",
                "/api/v2/volcano/list/status",
                "/api/v2/volcano/var",
                "/api/v2/ground-movement",
            ],
        },
        sumber={"url": settings.magma_url, "diambil_pada": None, "umur_detik": None},
        stale=False,
        catatan_lensa=None,
    ).model_dump()


@router.get("/conformity")
def conformity():
    con = connect()
    try:
        rows = con.execute(
            """
            SELECT c1.code, c1.hasil, c1.waktu, c1.nilai_per_sumber_json
            FROM conformity_log c1
            JOIN (
                SELECT code, MAX(id) AS max_id FROM conformity_log GROUP BY code
            ) latest ON latest.max_id = c1.id
            ORDER BY c1.code
            """
        ).fetchall()
        items = []
        for r in rows:
            import json
            items.append({
                "code": r["code"],
                "hasil": r["hasil"],
                "waktu": r["waktu"],
                "nilai_per_sumber": json.loads(r["nilai_per_sumber_json"] or "{}"),
            })
        now = datetime.now(UTC)
        latest_time = max((_parse_iso(r["waktu"]) for r in rows if r["waktu"]), default=None)
        age = int((now - latest_time).total_seconds()) if latest_time else None
        return Envelope(
            data={"items": items},
            sumber={"url": "internal://conformity_log", "diambil_pada": latest_time.isoformat() if latest_time else None, "umur_detik": age},
            stale=latest_time is None,
            catatan_lensa=None if items else "Belum ada hasil uji kesesuaian.",
        ).model_dump()
    finally:
        con.close()
