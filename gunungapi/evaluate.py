"""Evaluasi parser kalimat gempa terhadap label manual.

Definisi per kolom (jenis, jumlah, amp_min, ..., amp_dominan):
- prediksi dihitung hanya bila parser `yakin`; kalau tidak yakin, kartu menampilkan kalimat asli,
  jadi semua kolom dianggap "tidak dikeluarkan" (abstain).
- presisi = prediksi non-kosong yang benar / semua prediksi non-kosong
- recall  = prediksi non-kosong yang benar / semua label non-kosong
- salah baca diam-diam = parser yakin DAN mengeluarkan nilai DAN nilai itu salah
  (termasuk mengeluarkan nilai padahal label kosong). Ini kesalahan paling berbahaya.
Selang kepercayaan 95%: Wilson score interval.

Pemakaian: python -m gunungapi.evaluate  -> menulis data/evaluation.json (bagian gunung_api)
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from gunungapi.parse_var import FIELDS, parse_kalimat

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "data" / "labels"
OUT = ROOT / "data" / "evaluation.json"
NUM_FIELDS = [f for f in FIELDS if f != "jenis"]


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]


def load_labels(name: str) -> dict[str, dict]:
    rows = {}
    with open(LAB / name, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            lab = {"jenis": r["jenis"] or None, "nihil": r["nihil"] == "1"}
            for k in NUM_FIELDS:
                v = r[k]
                lab[k] = None if v == "" else (int(v) if k == "jumlah" else float(v))
            rows[r["id"]] = lab
    return rows


def load_sentences() -> dict[str, dict]:
    out = {}
    with open(LAB / "kalimat_sampel.jsonl", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            out[d["id"]] = d
    return out


def same(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(float(a) - float(b)) < 1e-9


def evaluate(labels: dict, sentences: dict) -> dict:
    per = {f: {"tp": 0, "pred": 0, "gold": 0, "silent": 0} for f in (*FIELDS, "nihil")}
    exact = abstain = 0
    errors = []
    for sid, gold in labels.items():
        p = parse_kalimat(sentences[sid]["kalimat"])
        if not p["yakin"]:
            abstain += 1
        all_ok = p["yakin"]
        diffs = {}
        for f in (*FIELDS, "nihil"):
            g = gold[f] if f != "nihil" else (gold["nihil"] or None)
            pr = (p[f] if f != "nihil" else (p["nihil"] or None)) if p["yakin"] else None
            if g is not None:
                per[f]["gold"] += 1
            if pr is not None:
                per[f]["pred"] += 1
                if same(pr, g):
                    per[f]["tp"] += 1
                else:
                    per[f]["silent"] += 1
            if not same(pr, g):
                all_ok = False
                diffs[f] = {"label": g, "parser": pr}
        exact += all_ok
        if diffs:
            errors.append({"id": sid, "kalimat": sentences[sid]["kalimat"], "yakin": p["yakin"],
                           "alasan_parser": p["alasan"], "beda": diffs})
    n = len(labels)
    kolom = {}
    for f, c in per.items():
        kolom[f] = {
            "presisi": round(c["tp"] / c["pred"], 4) if c["pred"] else None,
            "presisi_ci95": wilson(c["tp"], c["pred"]),
            "recall": round(c["tp"] / c["gold"], 4) if c["gold"] else None,
            "recall_ci95": wilson(c["tp"], c["gold"]),
            "benar": c["tp"], "dikeluarkan": c["pred"], "label_terisi": c["gold"],
            "salah_baca_diam_diam": c["silent"],
        }
    return {
        "n_kalimat": n,
        "kalimat_benar_semua_kolom": exact,
        "kalimat_benar_ci95": wilson(exact, n),
        "kalimat_tidak_yakin": abstain,
        "salah_baca_diam_diam_total": sum(c["silent"] for c in per.values()),
        "kalimat_dengan_salah_baca_diam_diam": sum(
            1 for e in errors if e["yakin"] and any(d["parser"] is not None for d in e["beda"].values())),
        "per_kolom": kolom,
        "kesalahan": errors,
    }


def main():
    sentences = load_sentences()
    frozen = (LAB / "FROZEN_TEST.sha256").read_text().split()[0]
    actual = hashlib.sha256((LAB / "label_test.tsv").read_bytes()).hexdigest()
    if frozen != actual:
        raise SystemExit("label_test.tsv berubah setelah dibekukan! Evaluasi dihentikan.")
    result = {
        "dibuat_at": datetime.now(timezone.utc).isoformat(),
        "metode": ("Label manual per kalimat; presisi/recall per kolom; Wilson 95%; "
                   "prediksi hanya dihitung bila parser yakin."),
        "label_oleh": ("Asisten AI (Claude) membaca setiap kalimat mentah tanpa melihat keluaran parser; "
                       "perlu ditinjau ulang oleh anggota tim B."),
        "hash_set_uji": actual,
        "pengembangan": evaluate(load_labels("label_dev.tsv"), sentences),
        "uji_akhir": evaluate(load_labels("label_test.tsv"), sentences),
    }
    allj = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    allj["gunung_api_parser"] = result
    OUT.write_text(json.dumps(allj, ensure_ascii=False, indent=2), encoding="utf-8")
    for split in ("pengembangan", "uji_akhir"):
        r = result[split]
        print(f"== {split}: {r['kalimat_benar_semua_kolom']}/{r['n_kalimat']} kalimat benar semua kolom "
              f"(CI95 {r['kalimat_benar_ci95']}), tidak yakin={r['kalimat_tidak_yakin']}, "
              f"salah baca diam-diam={r['salah_baca_diam_diam_total']} kolom")
        for f, k in r["per_kolom"].items():
            print(f"   {f:12s} P={k['presisi']} {k['presisi_ci95']} R={k['recall']} {k['recall_ci95']} "
                  f"({k['benar']}/{k['dikeluarkan']}/{k['label_terisi']}) diam={k['salah_baca_diam_diam']}")
        for e in r["kesalahan"]:
            print("   SALAH", e["id"], e["kalimat"], e["beda"], e["alasan_parser"])


if __name__ == "__main__":
    main()
