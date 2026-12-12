"""Create snapshot.sqlite for the data-science role, WITHOUT credentials.

The token table and login metadata are removed so the snapshot is safe to share.
Run hourly (cron) to keep the snapshot fresh.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402
from app.services.snapshot import export_snapshot  # noqa: E402

def main() -> int:
    if not Path(config.DB_PATH).exists():
        print("database belum ada:", config.DB_PATH, file=sys.stderr)
        return 1
    try:
        snapshot = export_snapshot()
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    size = snapshot.stat().st_size
    print(f"snapshot siap: {snapshot} ({size} bytes) — token/kredensial dihapus")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())