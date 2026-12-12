"""Runner ingest terjadwal.

Jalankan sebagai proses terpisah:
    python -m lensa.app.ingest.jobs once
    python -m lensa.app.ingest.jobs loop

Job rutin memakai MagmaClient (satu-satunya pemanggil MAGMA).
"""
from __future__ import annotations

import argparse
import time
from datetime import datetime, timezone

from ..config import get_settings
from ..db import connect
from ..services.conformity import record_conformity, run_conformity_check
from ..services.ingest import (
    ingest_ground_movements,
    ingest_latest_var,
    ingest_regions,
    ingest_volcano_list,
    ingest_volcano_status,
)

UTC = timezone.utc


def run_once() -> dict:
    settings = get_settings()
    results = {}
    # urutan aman: list gunung dulu, lalu status, lalu var, lalu wilayah/gerakan tanah
    for name, fn in [
        ("volcano_list", lambda: ingest_volcano_list(settings.db_path)),
        ("volcano_status", lambda: ingest_volcano_status(settings.db_path)),
        ("var_latest", lambda: ingest_latest_var(settings.db_path)),
        ("ground_movements", lambda: ingest_ground_movements(settings.db_path)),
    ]:
        try:
            results[name] = fn()
        except Exception as e:
            results[name] = {"error": type(e).__name__}

    # regions opsional (lebih berat) - jalankan kalau tabel masih kosong
    con = connect(settings.db_path)
    try:
        n = con.execute("SELECT COUNT(*) FROM region").fetchone()[0]
    finally:
        con.close()
    if n == 0:
        try:
            results["regions"] = ingest_regions(settings.db_path)
        except Exception as e:
            results["regions"] = {"error": type(e).__name__}
    else:
        results["regions"] = {"skipped": "already_filled", "count": int(n)}

    # Conformity: coba bandingkan 4 sumber MAGMA. Jangan gagalkan seluruh job.
    try:
        results["conformity"] = run_conformity_check(settings.db_path)
    except Exception as e:
        # fallback minimal: simpan snapshot nilai status tunggal (hasil akan unavailable, bukan mismatch)
        con = connect(settings.db_path)
        try:
            rows = con.execute("SELECT code, level, nama_level FROM volcano_status_snapshot WHERE is_current=1").fetchall()
            for r in rows:
                record_conformity(r["code"], {"volcano_list_status": {"level": r["level"], "nama_level": r["nama_level"]}}, db_path=settings.db_path)
            results["conformity"] = {"error": type(e).__name__, "fallback_records": len(rows)}
        finally:
            con.close()
    return results


def run_loop(interval_s: int = 300) -> None:
    while True:
        started = datetime.now(UTC).isoformat()
        try:
            results = run_once()
            print(f"[{started}] ingest ok: {results}", flush=True)
        except Exception as e:
            # Jangan cetak detail yang bisa mengandung rahasia.
            print(f"[{started}] ingest error: {type(e).__name__}", flush=True)
        time.sleep(interval_s)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["once", "loop"], nargs="?", default="once")
    parser.add_argument("--interval", type=int, default=300)
    args = parser.parse_args()
    if args.mode == "once":
        print(run_once())
    else:
        run_loop(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
