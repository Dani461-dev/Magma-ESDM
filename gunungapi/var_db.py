"""Baca semua laporan VAR yang sudah ter-cache di data/snapshot.sqlite (tanpa memanggil API)."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from lensa.gateway import DB_PATH


def iter_var(con: sqlite3.Connection | None = None, code: str | None = None):
    """Hasilkan dict laporan VAR unik per (code, noticenumber), beserta fetched_at & sumber."""
    own = con is None
    con = con or sqlite3.connect(DB_PATH)
    rows = con.execute(
        "SELECT source_endpoint, params, fetched_at, raw_json FROM raw_response "
        "WHERE status_code=200 AND (source_endpoint LIKE '/api/v2/volcano/var/%' "
        "OR source_endpoint = '/api/v2/volcano/var')").fetchall()
    seen = set()
    for endpoint, params, fetched_at, raw in rows:
        body = json.loads(raw)
        items = body.get("data", []) if isinstance(body, dict) and "data" in body else (
            body if isinstance(body, list) else [body])
        for it in items:
            if not isinstance(it, dict) or "laporan_terakhir" not in it:
                continue
            c = it["gunung_api"]["code"]
            nn = it["laporan_terakhir"]["noticenumber"]
            if (code and c != code) or (c, nn) in seen:
                continue
            seen.add((c, nn))
            yield {**it, "_source_endpoint": endpoint, "_params": params, "_fetched_at": fetched_at}
    if own:
        con.close()


def jenis_laporan(item: dict) -> str:
    """'6 Jam' / '24 Jam' dll. dari share.description (teks resmi)."""
    desc = (item.get("share") or {}).get("description") or ""
    import re
    m = re.search(r"Laporan\s+(\d+\s*Jam)", desc)
    return m.group(1) if m else "?"
