"""Seed an existing bearer token into the local SQLite store.

Useful to reuse a token that was obtained manually (respecting the
1-successful-login-per-hour rule) without triggering another login.

Usage:
    MAGMA_SEED_TOKEN="<token>" MAGMA_SEED_EXPIRED_AT="2026-12-13 00:00:00" \
        .venv/bin/python scripts/seed_token.py
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402


def main() -> int:
    token = os.getenv("MAGMA_SEED_TOKEN", "").strip()
    if not token:
        print("MAGMA_SEED_TOKEN is required", file=sys.stderr)
        return 1
    expired_at = os.getenv("MAGMA_SEED_EXPIRED_AT", "").strip() or None
    db.save_token(token, expired_at)
    db.set_meta("last_login_at", str(time.time()))
    if expired_at:
        db.set_meta("token_expired_at", expired_at)
    print("token seeded; expired_at =", expired_at)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
