from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from ..config import get_settings
from ..db import connect
from .common import parse_iso as _parse_iso

UTC = timezone.utc


def _latest_snapshot(con, code: str):
    return con.execute(
        """
        SELECT code, level, nama_level, tanggal, source_url, fetched_at, raw_json
        FROM volcano_status_snapshot
        WHERE code=? AND is_current=1
        ORDER BY fetched_at DESC, id DESC
        LIMIT 1
        """,
        (code,),
    ).fetchone()


def _latest_conformity(con, code: str):
    return con.execute(
        """
        SELECT hasil, waktu, nilai_per_sumber_json
        FROM conformity_log
        WHERE code=?
        ORDER BY waktu DESC, id DESC
        LIMIT 1
        """,
        (code,),
    ).fetchone()


def get_official_status(code: str, now: datetime | None = None, db_path: str | None = None) -> dict[str, Any]:
    """Satu-satunya jalan untuk status resmi gunung api.

    Fail-closed: kembalikan unavailable jika data tidak ada, basi, atau mismatch.
    """
    settings = get_settings()
    now = (now or datetime.now(UTC)).astimezone(UTC)
    con = connect(db_path or settings.db_path)
    try:
        row = _latest_snapshot(con, code)
        if row is None:
            return {
                "data": {"code": code, "status": "unavailable", "level": None, "nama_level": None, "tanggal": None},
                "sumber": None,
                "stale": True,
                "catatan_lensa": "Data status belum tersedia.",
            }

        fetched_at = _parse_iso(row["fetched_at"])
        age_s = int((now - fetched_at).total_seconds()) if fetched_at else None
        sumber = {
            "url": row["source_url"],
            "diambil_pada": row["fetched_at"],
            "umur_detik": age_s,
        }

        # Fail-closed: data basi
        if age_s is None or age_s > settings.status_max_age_s:
            return {
                "data": {"code": code, "status": "unavailable", "level": None, "nama_level": None, "tanggal": row["tanggal"]},
                "sumber": sumber,
                "stale": True,
                "catatan_lensa": "Data status lebih lama dari batas aman tampil; status disembunyikan.",
            }

        # Fail-closed: mismatch dari uji kesesuaian
        conf = _latest_conformity(con, code)
        if conf and conf["hasil"] == "mismatch":
            return {
                "data": {"code": code, "status": "unavailable", "level": None, "nama_level": None, "tanggal": row["tanggal"]},
                "sumber": sumber,
                "stale": True,
                "catatan_lensa": "Status dari beberapa sumber MAGMA tidak sama; status disembunyikan sampai cocok.",
            }

        # Normal: tampilkan apa adanya dari MAGMA
        return {
            "data": {
                "code": code,
                "status": "available",
                "level": row["level"],
                "nama_level": row["nama_level"],
                "tanggal": row["tanggal"],
            },
            "sumber": sumber,
            "stale": False,
            "catatan_lensa": None,
        }
    finally:
        con.close()
