from __future__ import annotations

from fastapi import APIRouter, Path

from ..db import connect
from ..errors import error_response
from ..schemas import Envelope
from ..services.status import get_official_status

router = APIRouter(prefix="/volcanoes", tags=["volcanoes"])


@router.get("")
def list_volcanoes():
    con = connect()
    try:
        rows = con.execute(
            "SELECT code, nama, lat, lon, elevation_m, smithsonian_id FROM volcano ORDER BY nama"
        ).fetchall()
        items = [dict(r) for r in rows]
        return Envelope(
            data={"items": items},
            sumber={"url": "internal://volcano", "diambil_pada": None, "umur_detik": None},
            stale=len(items) == 0,
            catatan_lensa=None if items else "Data gunung api belum diisi. Jalankan ingest.",
        ).model_dump()
    finally:
        con.close()


@router.get("/{code}/status")
def volcano_status(code: str = Path(..., min_length=2, max_length=20)):
    con = connect()
    try:
        exists = con.execute("SELECT 1 FROM volcano WHERE code=? LIMIT 1", (code,)).fetchone()
    finally:
        con.close()
    # tetap izinkan cek status walau volcano belum ada; status service akan unavailable
    result = get_official_status(code)
    # kalau benar-benar tidak ada di DB sama sekali dan tidak ada snapshot, tetap 200 unavailable
    if not exists and result["data"]["status"] == "unavailable" and result["sumber"] is None:
        # bisa juga 404; tapi untuk fail-closed lebih aman unavailable? brief bilang 404 untuk code tidak ada.
        return error_response(404, "tidak_ditemukan", "Kode gunung api tidak ditemukan.")
    return result
