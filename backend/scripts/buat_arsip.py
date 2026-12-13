"""Ekspor respons API MAGMA terbaru dari database lokal ke seed/arsip_respons.json.gz.

Arsip ini ikut di repo supaya aplikasi tetap menampilkan data (berlabel "arsip") saat server
MAGMA tidak terjangkau atau kredensial tidak ada. Jalankan ulang bila ingin menyegarkan arsip:
    python scripts/buat_arsip.py
"""
from __future__ import annotations

import gzip
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import config  # noqa: E402


def main() -> None:
    sumber = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True)
    baris = sumber.execute(
        """SELECT endpoint, params, fetched_at, raw FROM responses r
           WHERE status = 200 AND raw IS NOT NULL
             AND id = (SELECT MAX(id) FROM responses
                       WHERE endpoint = r.endpoint AND params = r.params AND status = 200)
           ORDER BY endpoint, params"""
    ).fetchall()
    sumber.close()
    tujuan = ROOT / "seed" / "arsip_respons.json.gz"
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(tujuan, "wt", encoding="utf-8") as f:
        json.dump([list(b) for b in baris], f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(baris)} respons -> {tujuan} ({tujuan.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
