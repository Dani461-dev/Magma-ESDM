"""Jalankan parser pada seluruh arsip VAR yang ter-cache dan laporkan:
- jumlah kalimat, % yakin, jenis yang belum dikenal (perlu tinjauan), contoh kalimat tidak yakin,
- cek kewajaran tambahan (S-P > lama gempa) sebagai catatan kualitas data sumber.
Hasil masuk ke data/evaluation.json -> gunung_api_arsip.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from gunungapi.parse_var import parse_kalimat
from gunungapi.var_db import iter_var

OUT = Path(__file__).resolve().parent.parent / "data" / "evaluation.json"


def main():
    total = yakin = nihil = 0
    gunung, tahun = Counter(), Counter()
    jenis, jenis_baru, alasan = Counter(), Counter(), Counter()
    contoh_tidak_yakin, sp_gt_dur = [], []
    seen = set()
    for it in iter_var():
        lap = it["laporan_terakhir"]
        for s in (lap.get("gempa") or {}).get("deskripsi") or []:
            if not s or not s.strip() or s in seen:
                continue
            seen.add(s)
            p = parse_kalimat(s)
            total += 1
            gunung[it["gunung_api"]["code"]] += 1
            tahun[lap["tanggal"][:4]] += 1
            nihil += p["nihil"]
            if p["yakin"]:
                yakin += 1
                if p["jenis"]:
                    jenis[p["jenis"]] += 1
                    if not p["jenis_dikenal"]:
                        jenis_baru[p["jenis"]] += 1
                if p["sp_max"] and p["dur_max"] and p["sp_max"] > p["dur_max"]:
                    sp_gt_dur.append(s.strip())
            else:
                for a in p["alasan"]:
                    alasan[a.split(":")[0]] += 1
                if len(contoh_tidak_yakin) < 30:
                    contoh_tidak_yakin.append({"kalimat": s.strip(), "alasan": p["alasan"]})
    res = {
        "kalimat_unik": total, "yakin": yakin, "tidak_yakin": total - yakin, "nihil": nihil,
        "persen_yakin": round(100 * yakin / total, 2) if total else None,
        "per_gunung": dict(gunung), "per_tahun": dict(sorted(tahun.items())),
        "jenis": dict(jenis.most_common()), "jenis_perlu_tinjauan": dict(jenis_baru),
        "alasan_tidak_yakin": dict(alasan), "contoh_tidak_yakin": contoh_tidak_yakin,
        "catatan_sumber_sp_lebih_dari_lama_gempa": sp_gt_dur[:20],
        "n_sp_lebih_dari_lama_gempa": len(sp_gt_dur),
    }
    allj = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    allj["gunung_api_arsip"] = res
    OUT.write_text(json.dumps(allj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "contoh_tidak_yakin"}, ensure_ascii=False, indent=1))
    for c in contoh_tidak_yakin:
        print("TIDAK YAKIN:", c)


if __name__ == "__main__":
    main()
