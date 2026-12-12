from __future__ import annotations

from fastapi import APIRouter, Query

from ..db import connect
from ..schemas import Envelope

router = APIRouter(prefix="/regions", tags=["regions"])


@router.get("/provinces")
def provinces():
    con = connect()
    try:
        rows = con.execute("SELECT id, nama FROM region WHERE jenis='province' ORDER BY nama").fetchall()
        items = [dict(r) for r in rows]
        return Envelope(data={"items": items}, sumber=None, stale=len(items)==0, catatan_lensa=None if items else "Data wilayah belum diisi. Jalankan ingest wilayah.").model_dump()
    finally:
        con.close()


@router.get("/cities")
def cities(province_id: str | None = Query(None)):
    con = connect()
    try:
        if province_id:
            rows = con.execute("SELECT id, nama, parent_id FROM region WHERE jenis='city' AND parent_id=? ORDER BY nama", (province_id,)).fetchall()
        else:
            rows = con.execute("SELECT id, nama, parent_id FROM region WHERE jenis='city' ORDER BY nama LIMIT 500").fetchall()
        items = [dict(r) for r in rows]
        return Envelope(data={"items": items}, sumber=None, stale=len(items)==0, catatan_lensa=None if items else "Data wilayah belum diisi. Jalankan ingest wilayah.").model_dump()
    finally:
        con.close()
