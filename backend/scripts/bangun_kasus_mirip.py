"""Hitung tetangga "kasus serupa" dari embedding multilingual-e5-small milik tim data.

Embedding dibuat sekali oleh `python -m gerakantanah.kasus_mirip siapkan` (data/emb_e5_small.npz)
dari bagian kejadian tiap kajian (situasi, faktor penyebab, mekanisme). Skrip ini hanya
mengalikan vektor yang sudah ada, lalu menyimpan lima tetangga terdekat dari kabupaten/kota
lain ke backend/app/kasus_mirip_e5.json. Server tidak perlu memuat model saat berjalan.

    python backend/scripts/bangun_kasus_mirip.py
"""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AKAR = Path(__file__).resolve().parents[2]
EMB = AKAR / "data" / "emb_e5_small.npz"
ARSIP = AKAR / "data" / "snapshot.sqlite"
KELUAR = AKAR / "backend" / "app" / "kasus_mirip_e5.json"
JUMLAH = 5


def main() -> int:
    if not EMB.exists() or not ARSIP.exists():
        print(f"Butuh {EMB} dan {ARSIP}.", file=sys.stderr)
        return 1
    z = np.load(EMB, allow_pickle=False)
    ids = [str(i) for i in z["ids"]]
    emb = z["emb"].astype(np.float32)
    con = sqlite3.connect(ARSIP)
    kab = dict(con.execute("SELECT id, kabupaten_kota FROM kajian").fetchall())
    skor = emb @ emb.T
    tetangga: dict[str, list[list]] = {}
    for i, kid in enumerate(ids):
        urut = np.argsort(-skor[i])
        hasil = []
        for j in urut:
            if j == i or (kab.get(ids[j]) or "").lower() == (kab.get(kid) or "").lower():
                continue
            hasil.append([ids[j], round(float(skor[i, j]), 4)])
            if len(hasil) == JUMLAH:
                break
        tetangga[kid] = hasil
    KELUAR.write_text(
        json.dumps(
            {
                "model": "intfloat/multilingual-e5-small",
                "teks": "bagian kejadian kajian (situasi, faktor penyebab, mekanisme)",
                "aturan": "tetangga dari kabupaten/kota lain, cosine tertinggi dulu",
                "dibuat": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "jumlah_kajian": len(ids),
                "tetangga": tetangga,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    print(f"{len(ids)} kajian -> {KELUAR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
