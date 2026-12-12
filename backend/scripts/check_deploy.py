"""Check outbound connectivity to MAGMA from the current machine/deploy host.

Run this on the deploy server BEFORE relying on it. It does not log in, so it
does not consume the 1-login/hour budget.

Usage (from backend/): .venv/bin/python scripts/check_deploy.py
"""

from __future__ import annotations

import socket
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

BASE = "https://vsi.esdm.go.id/data"
WMS = f"{BASE}/api/public/geohazard/map-layer/wms"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36",
    "Accept": "*/*",
}


def main() -> int:
    host = "vsi.esdm.go.id"
    print("• DNS", host)
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        print("  ->", sorted({info[4][0] for info in infos}))
    except Exception as exc:  # noqa: BLE001
        print("  GAGAL:", exc)
        print("  Laporkan ke panitia dengan IP publik server + screenshot.")
        return 1

    checks = {
        "GetLegendGraphic": f"{WMS}?service=WMS&version=1.1.1&request=GetLegendGraphic"
        "&layer=pmbgi:zkgt_indonesia&format=image/png",
        "GetMap": f"{WMS}?service=WMS&version=1.1.1&request=GetMap"
        "&layers=pmbgi:zkgt_indonesia&styles=&srs=EPSG:4326"
        "&bbox=107.4,-7.8,108.2,-6.9&width=256&height=256&format=image/png",
        "GetFeatureInfo": f"{WMS}?service=WMS&version=1.1.1&request=GetFeatureInfo"
        "&layers=pmbgi:zkgt_indonesia&query_layers=pmbgi:zkgt_indonesia&styles="
        "&srs=EPSG:4326&bbox=107.695,-7.475,107.705,-7.465&width=101&height=101"
        "&x=50&y=50&info_format=application/json",
    }

    ok = True
    for name, url in checks.items():
        start = time.time()
        try:
            response = httpx.get(url, headers=HEADERS, timeout=60, follow_redirects=True)
            elapsed = round((time.time() - start) * 1000)
            print(f"• {name}: HTTP {response.status_code} ({elapsed} ms, {response.headers.get('content-type')})")
            if name == "GetMap" and response.status_code == 403:
                print("  ! GetMap diblokir WAF. Gunakan fallback legenda + GetFeatureInfo + tabel.")
                ok = False
        except Exception as exc:  # noqa: BLE001
            print(f"• {name}: GAGAL {exc}")
            ok = False
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
