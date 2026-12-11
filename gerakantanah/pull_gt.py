"""Tarik semua kajian gerakan tanah: daftar (15 per halaman) + detail per kajian.
Respons ter-cache di data/snapshot.sqlite (raw_response); aman dijalankan ulang.

    python -m gerakantanah.pull_gt
"""
from __future__ import annotations

import sys

from lensa.gateway import Gateway, QuotaError


def main() -> None:
    gw = Gateway()
    ids: list[str] = []
    page = 1
    while True:
        # Daftar berubah saat ada kajian baru -> cache maksimal 6 jam
        status, body = gw.get("/api/v2/ground-movement", {"page": page}, max_age_s=6 * 3600)
        data = body.get("data", []) if isinstance(body, dict) else []
        print(f"daftar halaman {page}: HTTP {status}, {len(data)} kajian", flush=True)
        ids += [d["id"] for d in data]
        last = (body.get("meta") or {}).get("last_page", page) if isinstance(body, dict) else page
        if status != 200 or page >= last:
            break
        page += 1
    print(f"total id: {len(ids)} (unik {len(set(ids))})", flush=True)
    for i, kid in enumerate(dict.fromkeys(ids), 1):
        status, _ = gw.get(f"/api/v2/ground-movement/{kid}")
        if i % 20 == 0 or status != 200:
            print(f"detail {i}/{len(set(ids))}: HTTP {status}", flush=True)
    print("Panggilan hari ini:", gw.calls_today())


if __name__ == "__main__":
    try:
        main()
    except QuotaError as e:
        print("BERHENTI:", e)
        sys.exit(1)
