"""Backfill arsip VAR per gunung.

Contoh:
    python -m lensa.app.ingest.backfill SMR 2015-05-01
"""
from __future__ import annotations

import sys

from ..services.ingest import backfill_var


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print("Usage: python -m lensa.app.ingest.backfill <VOLCANO_CODE> [START_DATE]")
        return 2
    code = argv[0]
    start = argv[1] if len(argv) > 1 else "2015-05-01"
    result = backfill_var(code, start_date=start)
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
