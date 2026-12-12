"""Friday-night priority pull: status, areas, recent Semeru VAR, then snapshot.

Usage (from backend/): .venv/bin/python scripts/pull_priority.py
"""

from __future__ import annotations

import asyncio
import datetime as dt
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402
from app.gateway import gateway  # noqa: E402
from app.services.rekomendasi import build_versions, normalize_text  # noqa: E402
from app.services.var_history import fetch_var_items  # noqa: E402


async def run() -> int:
    print("• status gunung api")
    volcanoes = await gateway.fetch_json("/api/v2/volcano/list", ttl=0)
    status_date = await gateway.fetch_json("/api/v2/volcano/list/status-date", ttl=0)
    print(f"  {len(volcanoes['data'])} gunung; {len(status_date['data'].get('latest', []))} grup status")

    print("• wilayah provinsi")
    provinces = await gateway.fetch_json("/api/v2/area/provinces", ttl=0)
    print(f"  {len(provinces['data'].get('data', []))} provinsi")

    print("• riwayat VAR Semeru (90 hari terakhir)")
    today = dt.date.today()
    result = await fetch_var_items(
        "SMR",
        (today - dt.timedelta(days=90)).isoformat(),
        today.isoformat(),
        max_pages=3,
    )
    versions = build_versions(result["items"], fallback_code="SMR")
    for version in versions:
        db.upsert_rekomendasi(
            version["kode"],
            version["noticenumber"],
            version["tanggal"],
            version["teks"],
            normalize_text(version["teks"]),
            version["hash"],
            version["fields"],
            result["fetched_at"],
        )
    print(f"  {len(result['items'])} laporan, {len(versions)} versi unik")

    print("• snapshot")
    subprocess.run([sys.executable, str(Path(__file__).parent / "export_snapshot.py")], check=False)
    print("selesai. Lanjut: scripts/sync_kajian.py --max-pages 5 --with-details")
    return 0


def main() -> int:
    return asyncio.run(run())


if __name__ == "__main__":
    raise SystemExit(main())
