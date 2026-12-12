"""Probe MAGMA API aman untuk cek data awal.

Jangan mencetak kredensial. Dipakai oleh pemegang App ID.
"""
from __future__ import annotations

import json
import sys

from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent.parent / '.env')

from lensa.magma_client import MagmaClient, MagmaConfig


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print("Usage: python -m lensa.probe [status|garut|arsip <CODE>]")
        return 2
    cmd = argv[0]
    client = MagmaClient(MagmaConfig.from_env())
    try:
        if cmd == "status":
            r = client.get("/api/v2/volcano/list/status", max_age_s=0)
            body = r["body"]
            print(json.dumps({"status_code": r["status_code"], "keys": list(body.keys()) if isinstance(body, dict) else type(body).__name__}, ensure_ascii=False))
            return 0
        if cmd == "garut":
            prov = client.get("/api/v2/area/provinces")
            # Heuristik: cari Jawa Barat dan Garut
            print("probe garut: cek manual dari respons provinsi/kota (tidak dicetak penuh).")
            print("Jumlah provinsi:", len(prov["body"]) if isinstance(prov["body"], list) else "unknown")
            return 0
        if cmd == "arsip" and len(argv) > 1:
            code = argv[1]
            r = client.get(f"/api/v2/volcano/var/{code}", {"page": 1}, max_age_s=0)
            body = r["body"]
            data = body.get("data", []) if isinstance(body, dict) else []
            print(json.dumps({"code": code, "count": len(data), "status_code": r["status_code"]}, ensure_ascii=False))
            return 0
        print("Perintah tidak dikenal")
        return 2
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
