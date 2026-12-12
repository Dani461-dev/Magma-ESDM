"""Saturday pull: long VAR history for Semeru + a few other volcanoes.

Usage (from backend/):
    .venv/bin/python scripts/pull_history.py
    .venv/bin/python scripts/pull_history.py --semeru-pages 20 --other-pages 8
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402
from app.gateway import gateway  # noqa: E402
from app.services.rekomendasi import build_versions, normalize_text  # noqa: E402
from app.services.var_history import fetch_var_items  # noqa: E402

DEFAULT_NAMES = ["Semeru", "Merapi", "Ibu", "Lewotobi Perempuan", "Marapi"]


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


async def resolve_codes(names: list[str]) -> dict[str, str]:
    listing = await gateway.fetch_json("/api/v2/volcano/list", ttl=3600)
    lookup = {
        _norm(item.get("ga_nama_gapi")): item.get("ga_code")
        for item in listing["data"]
        if isinstance(item, dict)
    }
    resolved: dict[str, str] = {}
    for name in names:
        code = lookup.get(_norm(name))
        if code:
            resolved[name] = code
        else:
            print(f"  ! {name}: kode tidak ditemukan", file=sys.stderr)
    return resolved


async def pull(code: str, start: str, end: str, max_pages: int) -> tuple[int, int]:
    result = await fetch_var_items(code, start, end, max_pages)
    versions = build_versions(result["items"], fallback_code=code)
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
    print(f"  {code}: {len(result['items'])} laporan → {len(versions)} versi unik")
    return len(result["items"]), len(versions)


async def run(args: argparse.Namespace) -> int:
    names = [name.strip() for name in args.names.split(",") if name.strip()]
    codes = await resolve_codes(names)
    today = dt.date.today()

    if "Semeru" in codes:
        print("• Semeru sejak Juli 2024")
        await pull(
            codes["Semeru"], "2024-07-01", today.isoformat(), args.semeru_pages
        )

    for name, code in codes.items():
        if name == "Semeru":
            continue
        print(f"• {name} ({code}) setahun terakhir")
        await pull(
            code,
            (today - dt.timedelta(days=365)).isoformat(),
            today.isoformat(),
            args.other_pages,
        )

    print("selesai. Jalankan scripts/export_snapshot.py untuk membagikan snapshot.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--names", default=",".join(DEFAULT_NAMES))
    parser.add_argument("--semeru-pages", type=int, default=20)
    parser.add_argument("--other-pages", type=int, default=8)
    args = parser.parse_args()
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
