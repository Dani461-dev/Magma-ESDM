"""Ambil 150 kalimat gempa acak (terstratifikasi gunung x tahun) dari laporan sampel,
lalu bagi menjadi 50 pengembangan + 100 uji akhir.

Keluaran: data/labels/kalimat_sampel.jsonl (id, split, code, tahun, noticenumber, kalimat)
Label diisi terpisah di data/labels/label_dev.jsonl dan label_test.jsonl.
Set uji dibekukan dengan hash SHA-256 di data/labels/FROZEN_TEST.sha256.
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

from gunungapi.pull_var import SAMPLE_VOLCANOES
from gunungapi.var_db import iter_var

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "labels"
SEED = 150
N_TOTAL, N_DEV = 150, 50


def main():
    strata = defaultdict(set)
    for it in iter_var():
        code = it["gunung_api"]["code"]
        if code not in SAMPLE_VOLCANOES or it["_source_endpoint"] != "/api/v2/volcano/var/filter":
            continue
        lap = it["laporan_terakhir"]
        year = lap["tanggal"][:4]
        for s in (lap.get("gempa") or {}).get("deskripsi") or []:
            if s and s.strip():
                strata[(code, year)].add((s.strip(), lap["noticenumber"]))
    rng = random.Random(SEED)
    pools = {k: sorted(v) for k, v in sorted(strata.items())}
    for v in pools.values():
        rng.shuffle(v)
    chosen, seen_text = [], set()
    # round-robin antar strata supaya tersebar di gunung dan tahun
    while len(chosen) < N_TOTAL and any(pools.values()):
        for k in list(pools):
            while pools[k]:
                s, nn = pools[k].pop()
                if s not in seen_text:
                    seen_text.add(s)
                    chosen.append({"code": k[0], "tahun": k[1], "noticenumber": nn, "kalimat": s})
                    break
            if len(chosen) >= N_TOTAL:
                break
    rng.shuffle(chosen)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "kalimat_sampel.jsonl", "w", encoding="utf-8") as f:
        for i, c in enumerate(chosen):
            c = {"id": f"K{i + 1:03d}", "split": "dev" if i < N_DEV else "test", **c}
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(chosen)} kalimat dari {len(strata)} strata (gunung x tahun)")
    by = defaultdict(int)
    for c in chosen:
        by[c["code"]] += 1
    print(dict(by))


if __name__ == "__main__":
    main()
