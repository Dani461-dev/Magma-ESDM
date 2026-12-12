"""Probe the approved WMS layers with a very small, bounded number of GetMap calls.

The hackathon rules allow roughly 25 tiles per layer at zoom 12 once per day.
This script defaults to ONE request per layer on purpose: the upstream WAF
currently rejects GetMap with HTTP 403, and hammering it can get the IP blocked.

Usage (from backend/):
    .venv/bin/python scripts/sample_wms_tiles.py
    .venv/bin/python scripts/sample_wms_tiles.py --max-tiles 25   # only if GetMap works
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402
from app.wms import prakiraan_layer  # noqa: E402

BASE = "https://vsi.esdm.go.id/data/api/public/geohazard/map-layer/wms"
LAYERS = [
    "pmbgi:ga_rek",
    "pmbgi:KRB_GA_2023_KSP",
    "pmbgi:zkgt_indonesia",
    prakiraan_layer(),
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36",
    "Accept": "image/png,image/*,*/*",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-tiles", type=int, default=1)
    args = parser.parse_args()

    for layer in LAYERS:
        for index in range(args.max_tiles):
            west, south, east, north = config.GARUT_BBOX
            url = (
                f"{BASE}?service=WMS&version=1.1.1&request=GetMap&layers={layer}"
                f"&styles=&srs=EPSG:4326&bbox={west},{south},{east},{north}"
                "&width=256&height=256&format=image/png&transparent=true"
            )
            try:
                response = httpx.get(url, headers=HEADERS, timeout=60)
            except Exception as exc:  # noqa: BLE001
                print(layer, "GAGAL", exc)
                return 2
            print(layer, index + 1, "->", response.status_code, response.headers.get("content-type"))
            if response.status_code == 403:
                print("  GetMap ditolak WAF. Berhenti; gunakan legenda + GetFeatureInfo.")
                return 2
            if response.status_code != 200:
                return 2
    print("selesai. Simpan hasil sesuai aturan cache harian (~25 tile/layer maks).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
