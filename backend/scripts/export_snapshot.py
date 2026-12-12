"""Create snapshot.sqlite for the data-science role, WITHOUT credentials.

The token table and login metadata are removed so the snapshot is safe to share.
Run hourly (cron) to keep the snapshot fresh.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config, db  # noqa: E402


def main() -> int:
    if not Path(config.DB_PATH).exists():
        print("database belum ada:", config.DB_PATH, file=sys.stderr)
        return 1

    snapshot = Path(config.SNAPSHOT_PATH)
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    temp = snapshot.with_suffix(".tmp")
    if temp.exists():
        temp.unlink()

    # Ensure the schema exists before copying.
    db.bump_daily_counter()

    # Safe online backup (works while the server has the DB open).
    source = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True)
    destination = sqlite3.connect(temp)
    with destination:
        source.backup(destination)
    source.close()

    destination.execute("DELETE FROM token")
    destination.execute(
        "DELETE FROM meta WHERE key LIKE 'last_login%' OR key LIKE 'token%'"
    )
    destination.commit()
    destination.execute("VACUUM")
    destination.commit()
    destination.close()

    temp.replace(snapshot)
    size = snapshot.stat().st_size
    print(f"snapshot siap: {snapshot} ({size} bytes) — token/kredensial dihapus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
