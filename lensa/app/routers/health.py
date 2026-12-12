from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from ..config import get_settings
from ..db import connect
from ..services.status import _parse_iso

router = APIRouter(tags=["meta"])
UTC = timezone.utc


def _job_status(con, job: str) -> dict:
    row = con.execute(
        "SELECT selesai, status, error FROM ingest_run WHERE job=? AND status='ok' ORDER BY id DESC LIMIT 1",
        (job,),
    ).fetchone()
    now = datetime.now(UTC)
    if not row:
        return {"job": job, "terakhir_sukses": None, "umur_detik": None, "status": "belum_pernah"}
    selesai = _parse_iso(row["selesai"])
    age = int((now - selesai).total_seconds()) if selesai else None
    return {"job": job, "terakhir_sukses": row["selesai"], "umur_detik": age, "status": "ok"}


@router.get("/health")
def health():
    settings = get_settings()
    con = connect()
    try:
        jobs = [
            _job_status(con, "volcano_list"),
            _job_status(con, "volcano_status"),
            _job_status(con, "var_latest"),
        ]
        # quota today
        start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        calls_today = con.execute("SELECT COUNT(*) FROM calls WHERE kind='api' AND ts >= ?", (start,)).fetchone()[0]
        any_ok = any(j["status"] == "ok" for j in jobs)
        return {
            "data": {
                "status": "ok" if any_ok else "degraded",
                "waktu_server": datetime.now(UTC).isoformat(),
                "db": settings.db_path_str,
                "jobs": jobs,
                "kuota": {
                    "dipakai_hari_ini": int(calls_today),
                    "batas_internal": settings.daily_soft_limit,
                    "batas_harian": 5000,
                    "sisa_internal": max(0, settings.daily_soft_limit - int(calls_today)),
                },
            },
            "sumber": None,
            "stale": not any_ok,
            "catatan_lensa": None,
        }
    finally:
        con.close()
