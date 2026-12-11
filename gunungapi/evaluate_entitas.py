"""Evaluasi ekstraksi entitas rekomendasi (jarak, arah, sungai) terhadap label manual.

Set pengembangan: teks unik Semeru, Guntur, Papandayan (15).
Set uji (dibekukan): teks unik Sinabung, Ili Lewotolok, Merapi (17), yaitu gunung yang tidak dipakai
saat menyetel ekstraktor.
Presisi/recall dihitung mikro pada pasangan (teks, entitas); CI 95% Wilson.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from gunungapi.evaluate import wilson
from gunungapi.rekomendasi_versi import entitas

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "data" / "labels"
OUT = ROOT / "data" / "evaluation.json"
JENIS = ("jarak", "arah", "sungai")


def load_teks() -> dict[str, dict]:
    with open(LAB / "rekomendasi_unik.jsonl", encoding="utf-8") as f:
        return {d["id"]: d for d in map(json.loads, f)}


def load_label(name: str) -> dict[str, dict[str, set]]:
    with open(LAB / name, encoding="utf-8") as f:
        return {r["id"]: {j: {x for x in (r[j] or "").split(";") if x} for j in JENIS}
                for r in csv.DictReader(f, delimiter="\t")}


def evaluate(labels: dict, teks: dict) -> dict:
    c = {j: {"tp": 0, "fp": 0, "fn": 0} for j in JENIS}
    tepat, kesalahan = 0, []
    for rid, gold in labels.items():
        pred = {j: set(v) for j, v in entitas(teks[rid]["teks"]).items()}
        ok = True
        beda = {}
        for j in JENIS:
            tp, fp, fn = pred[j] & gold[j], pred[j] - gold[j], gold[j] - pred[j]
            c[j]["tp"] += len(tp); c[j]["fp"] += len(fp); c[j]["fn"] += len(fn)
            if fp or fn:
                ok = False
                beda[j] = {"lebih": sorted(fp), "kurang": sorted(fn)}
        tepat += ok
        if beda:
            kesalahan.append({"id": rid, "code": teks[rid]["code"], "beda": beda})
    per = {}
    for j, k in c.items():
        npred, ngold = k["tp"] + k["fp"], k["tp"] + k["fn"]
        per[j] = {"presisi": round(k["tp"] / npred, 4) if npred else None,
                  "presisi_ci95": wilson(k["tp"], npred),
                  "recall": round(k["tp"] / ngold, 4) if ngold else None,
                  "recall_ci95": wilson(k["tp"], ngold), **k}
    return {"n_teks": len(labels), "teks_tepat_semua": tepat, "per_jenis": per, "kesalahan": kesalahan}


def main(split: str = "semua"):
    teks = load_teks()
    frozen = (LAB / "FROZEN_ENTITAS_TEST.sha256").read_text().split()[0]
    if hashlib.sha256((LAB / "entitas_test.tsv").read_bytes()).hexdigest() != frozen:
        raise SystemExit("entitas_test.tsv berubah setelah dibekukan!")
    res = {"dibuat_at": datetime.now(timezone.utc).isoformat(),
           "label_oleh": "Asisten AI (Claude), tanpa melihat keluaran ekstraktor; perlu tinjauan anggota B.",
           "hash_set_uji": frozen,
           "pengembangan": evaluate(load_label("entitas_dev.tsv"), teks)}
    if split == "semua":
        res["uji_akhir"] = evaluate(load_label("entitas_test.tsv"), teks)
        allj = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
        lama = allj.get("gunung_api_entitas") or {}
        if lama.get("uji_akhir") and lama.get("hash_set_uji") == frozen:
            # Angka uji resmi hanya ditulis sekali (jalankan pertama pada set beku).
            # Jalankan berikutnya dicatat terpisah supaya perbaikan pasca-uji tidak menimpa angka resmi.
            res["uji_akhir_terkini"] = res.pop("uji_akhir")
            res["uji_akhir"] = lama["uji_akhir"]
            res["perbaikan_pasca_uji"] = lama.get("perbaikan_pasca_uji", [])
        allj["gunung_api_entitas"] = res
        OUT.write_text(json.dumps(allj, ensure_ascii=False, indent=2), encoding="utf-8")
    for s in ("pengembangan", "uji_akhir", "uji_akhir_terkini"):
        if s not in res:
            continue
        r = res[s]
        print(f"== {s}: {r['teks_tepat_semua']}/{r['n_teks']} teks tepat semua")
        for j, k in r["per_jenis"].items():
            print(f"   {j:7s} P={k['presisi']} {k['presisi_ci95']} R={k['recall']} {k['recall_ci95']} "
                  f"tp={k['tp']} fp={k['fp']} fn={k['fn']}")
        for e in r["kesalahan"]:
            print("   SALAH", e)


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "semua")
