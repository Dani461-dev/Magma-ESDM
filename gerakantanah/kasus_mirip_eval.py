"""Evaluasi kasus mirip (P1): presisi@3 untuk BM25 vs e5 pada 15 kueri, dinilai dua orang.

Protokol:
  1. `buat`   pilih 15 kueri (seed tetap), kumpulkan kandidat top-3 kedua metode, GABUNGKAN dan ACAK
              (penilai tidak tahu metode), tulis lembar nilai CSV dan kunci metode terpisah.
  2. Dua penilai mengisi kolom `nilai_1` / `nilai_2` (1 = kejadian serupa, 0 = tidak) tanpa saling melihat.
  3. `hitung`  presisi@3 per metode, selang bootstrap 95% atas kueri, kappa Cohen antar penilai.

Kriteria nilai (ditulis sebelum melihat hasil): 1 jika kandidat adalah jenis gerakan tanah yang sama
(longsor, tanah longsor, aliran bahan rombakan, rayapan, amblesan, dst.) dengan pemicu atau setting yang
sebanding (hujan lebat, lereng, jenis batuan/tanah) sehingga rekomendasi PVMBG-nya layak dibaca untuk kueri.
0 jika jenisnya berbeda atau setting-nya jelas berbeda.

    python -m gerakantanah.kasus_mirip_eval buat
    python -m gerakantanah.kasus_mirip_eval hitung
"""
from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

import numpy as np

from gerakantanah.kasus_mirip import buka

DIR = Path("data/labels")
LEMBAR = DIR / "kasus_mirip_lembar.csv"
KUNCI = DIR / "kasus_mirip_kunci.json"
SEED = 12
N_KUERI = 15
K = 3


def pilih_kueri(p, n: int = N_KUERI, seed: int = SEED) -> list[str]:
    """Semua kajian Garut yang ada di korpus (sampai 5), sisanya acak dari kabupaten lain."""
    garut = [d["id"] for d in p.k if "GARUT" in d["kabupaten"].upper()][:5]
    lain = sorted(d["id"] for d in p.k if d["id"] not in garut)
    random.Random(seed).shuffle(lain)
    return (garut + lain)[:n]


def buat() -> None:
    p = buka()
    if p.emb is None:
        raise SystemExit("embedding e5 belum ada: jalankan `python -m gerakantanah.kasus_mirip siapkan`")
    kueri = pilih_kueri(p)
    rng = random.Random(SEED)
    baris, kunci = [], {"seed": SEED, "kueri": kueri, "metode": {}}
    for q in kueri:
        dq = p.k[p.idx[q]]
        top = {m: [j for j, _ in p.peringkat(q, m, K)] for m in ("bm25", "e5")}
        kunci["metode"][q] = top
        pool = sorted(set(top["bm25"]) | set(top["e5"]))
        rng.shuffle(pool)
        for c in pool:
            dc = p.k[p.idx[c]]
            baris.append({"kueri_id": q, "kueri_kabupaten": dq["kabupaten"], "kueri_kejadian": dq["kejadian"][:700],
                          "kandidat_id": c, "kandidat_kabupaten": dc["kabupaten"],
                          "kandidat_kejadian": dc["kejadian"][:700], "nilai_1": "", "nilai_2": ""})
    DIR.mkdir(parents=True, exist_ok=True)
    with open(LEMBAR, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(baris[0]))
        w.writeheader()
        w.writerows(baris)
    KUNCI.write_text(json.dumps(kunci, ensure_ascii=False, indent=1), encoding="utf-8")
    irisan = sum(len(set(v["bm25"]) & set(v["e5"])) for v in kunci["metode"].values())
    print(f"{len(kueri)} kueri, {len(baris)} pasang untuk dinilai; irisan top-3 kedua metode: {irisan}/{len(kueri)*K}")
    print(f"lembar: {LEMBAR}  (kunci metode: {KUNCI}; JANGAN dibuka penilai)")


def kappa(a: list[int], b: list[int]) -> float:
    a, b = np.array(a), np.array(b)
    po = float((a == b).mean())
    pe = float(a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean()))
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def hitung() -> dict:
    kunci = json.loads(KUNCI.read_text(encoding="utf-8"))
    nilai: dict[tuple[str, str], tuple[int, int]] = {}
    with open(LEMBAR, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["nilai_1"].strip() == "" or r["nilai_2"].strip() == "":
                raise SystemExit("lembar belum lengkap: isi nilai_1 dan nilai_2 untuk semua baris")
            nilai[(r["kueri_id"], r["kandidat_id"])] = (int(r["nilai_1"]), int(r["nilai_2"]))
    a = [v[0] for v in nilai.values()]
    b = [v[1] for v in nilai.values()]
    out = {"n_kueri": len(kunci["kueri"]), "n_pasang_dinilai": len(nilai), "kappa": round(kappa(a, b), 3),
           "kesepakatan": round(float(np.mean(np.array(a) == np.array(b))), 3), "metode": {}}
    rng = np.random.default_rng(SEED)
    for m in ("bm25", "e5"):
        per_kueri = []
        for q in kunci["kueri"]:
            r = [min(nilai[(q, c)]) for c in kunci["metode"][q][m]]  # relevan hanya jika KEDUA penilai setuju
            per_kueri.append(float(np.mean(r)) if r else 0.0)
        pk = np.array(per_kueri)
        boot = [rng.choice(pk, len(pk)).mean() for _ in range(5000)]
        out["metode"][m] = {"presisi_at_3": round(float(pk.mean()), 3),
                            "ci95": [round(float(np.percentile(boot, 2.5)), 3), round(float(np.percentile(boot, 97.5)), 3)],
                            "per_kueri": [round(x, 2) for x in per_kueri]}
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "buat":
        buat()
    elif cmd == "hitung":
        print(json.dumps(hitung(), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
