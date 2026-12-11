"""Tarik data VAR yang dibutuhkan peran B (bisa dijalankan ulang; respons ter-cache di SQLite).

1. sampel  : 6 gunung x tahun 2015-2026, satu jendela 3 hari acak per tahun (var/filter, halaman 1)
2. arsip   : laporan per gunung (var/{code}?page=N) mundur sampai tanggal batas
Pemakaian:
    python -m gunungapi.pull_var sampel
    python -m gunungapi.pull_var arsip SMR 2024-07-01
"""
from __future__ import annotations

import random
import sys
from datetime import date, timedelta

from lensa.gateway import Gateway, QuotaError

SAMPLE_VOLCANOES = ["SMR", "MER", "GUN", "PAP", "SIN", "LEW"]
SEED = 20261211


def pull_sample(gw: Gateway) -> None:
    rng = random.Random(SEED)
    yesterday = date.today() - timedelta(days=1)
    for code in SAMPLE_VOLCANOES:
        for year in range(2015, 2027):
            lo = date(year, 5, 1) if year == 2015 else date(year, 1, 1)
            hi = min(date(year, 12, 31), yesterday) - timedelta(days=3)
            start = lo + timedelta(days=rng.randrange((hi - lo).days + 1))
            end = start + timedelta(days=3)
            status, body = gw.get("/api/v2/volcano/var/filter", {
                "code": code, "start_date": start.isoformat(),
                "end_date": end.isoformat(), "page": 1})
            n = len(body.get("data", [])) if isinstance(body, dict) else 0
            print(f"{code} {year} {start}..{end} HTTP {status} laporan={n}", flush=True)


def pull_archive(gw: Gateway, code: str, since: str, max_pages: int = 400) -> None:
    for page in range(1, max_pages + 1):
        status, body = gw.get(f"/api/v2/volcano/var/{code}", {"page": page})
        data = body.get("data", []) if isinstance(body, dict) else []
        if status != 200 or not data:
            print(f"{code} halaman {page}: HTTP {status}, berhenti", flush=True)
            return
        oldest = min(d["laporan_terakhir"]["tanggal"] for d in data)
        print(f"{code} halaman {page}: {len(data)} laporan, tertua {oldest}", flush=True)
        if oldest < since:
            return


if __name__ == "__main__":
    gw = Gateway()
    try:
        if sys.argv[1] == "sampel":
            pull_sample(gw)
        elif sys.argv[1] == "arsip":
            pull_archive(gw, sys.argv[2], sys.argv[3])
    except QuotaError as e:
        print("BERHENTI:", e)
        sys.exit(1)
    finally:
        print("Panggilan hari ini:", gw.calls_today())
