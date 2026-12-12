"""Tarik laporan VAR terbaru (halaman 1) untuk gunung api di luar 6 gunung sampel.

Tujuan: teks rekomendasi baru untuk set uji konteks v2 yang belum pernah dilihat ekstraktor.
Satu panggilan per gunung; respons ter-cache di SQLite.
    python -m gunungapi.pull_rekomendasi_baru
"""
from __future__ import annotations

from lensa.gateway import Gateway, QuotaError

KODE = ["KRA", "AWU", "BRO", "DUK", "IBU", "KAR", "KER", "LWK", "LOK", "MAR", "RAU", "RIN", "SLA",
        "SOP", "TAM", "DEM", "GML", "GMK", "IYA", "SAN", "BAN", "RAN", "SOR"]

if __name__ == "__main__":
    gw = Gateway()
    try:
        for c in KODE:
            status, body = gw.get(f"/api/v2/volcano/var/{c}", {"page": 1})
            n = len(body.get("data", [])) if isinstance(body, dict) else 0
            print(c, "HTTP", status, "laporan", n, flush=True)
    except QuotaError as e:
        print("BERHENTI:", e)
    finally:
        gw.close() if hasattr(gw, "close") else None
