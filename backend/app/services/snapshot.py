from __future__ import annotations

import sqlite3
from pathlib import Path

from .. import config, db

def export_snapshot() -> Path:
    """Copy the DB to snapshot.sqlite with credentials stripped.

    Safe to run while the server has the DB open (SQLite online backup).
    Used by scripts/export_snapshot.py and the hourly server scheduler.
    """
    if not Path(config.DB_PATH).exists():
        raise FileNotFoundError(f"database belum ada: {config.DB_PATH}")

    snapshot = Path(config.SNAPSHOT_PATH)
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    temp = snapshot.with_suffix(".tmp")
    if temp.exists():
        temp.unlink()

    # Ensure the schema exists before copying.
    db.bump_daily_counter()

    source = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True)
    destination = sqlite3.connect(temp)
    try:
        with destination:
            source.backup(destination)
    finally:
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
    return snapshot