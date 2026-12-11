"""Evaluasi ekstraksi jarak_km + konteks dan sasaran (ekstraksi_rekomendasi.py) terhadap label manual.

Pembagian sama dengan evaluate_entitas.py:
  pengembangan = teks unik Semeru, Guntur, Papandayan
  uji (dibekukan) = teks unik Sinabung, Ili Lewotolok, Merapi

Untuk jarak, tiap butir dibandingkan menurut urutan kemunculan (nilai km + konteks):
  benar          : nilai dan konteks sama, ekstraktor yakin
  abstain        : ekstraktor tidak yakin (butir disembunyikan; aman tetapi tidak membantu)
  salah_diam     : ekstraktor yakin tetapi konteks/nilai salah (kesalahan berbahaya)
Sasaran: presisi/recall mikro pada pasangan (teks, sasaran).
Angka uji resmi ditulis sekali; jalankan berikutnya masuk 'uji_akhir_terkini'.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timezone

from gunungapi.ekstraksi_rekomendasi import ekstrak
from gunungapi.evaluate import wilson
from gunungapi.evaluate_entitas import LAB, OUT, load_teks

KUNCI = "gunung_api_konteks_rekomendasi"


def load_label(name: str) -> dict[str, dict]:
    out = {}
    with open(LAB / name, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            jk = [(float(x.split(":")[0]), x.split(":")[1]) for x in (r["jarak_konteks"] or "").split("|") if x]
            out[r["id"]] = {"jarak": jk, "sasaran": {x for x in (r["sasaran"] or "").split("|") if x}}
    return out


def evaluate(labels: dict, teks: dict) -> dict:
    j = {"n_gold": 0, "n_pred": 0, "benar": 0, "abstain": 0, "salah_diam": 0}
    s = {"tp": 0, "fp": 0, "fn": 0}
    kesalahan = []
    for rid, gold in labels.items():
        e = ekstrak(teks[rid]["teks"])
        pred = [(x["nilai_km"], x["konteks"], x["yakin"]) for x in e["jarak_km"]]
        j["n_gold"] += len(gold["jarak"]); j["n_pred"] += len(pred)
        beda = []
        if len(pred) != len(gold["jarak"]):
            beda.append({"jumlah_pred": len(pred), "jumlah_gold": len(gold["jarak"])})
        for i, (gv, gk) in enumerate(gold["jarak"]):
            if i >= len(pred):
                beda.append({"butir": i + 1, "gold": f"{gv:g}:{gk}", "pred": None})
                continue
            pv, pk, yakin = pred[i]
            if not yakin:
                j["abstain"] += 1
                beda.append({"butir": i + 1, "gold": f"{gv:g}:{gk}", "pred": "tidak_yakin"})
            elif abs(pv - gv) < 1e-9 and pk == gk:
                j["benar"] += 1
            else:
                j["salah_diam"] += 1
                beda.append({"butir": i + 1, "gold": f"{gv:g}:{gk}", "pred": f"{pv:g}:{pk}"})
        ps = set(e["sasaran"])
        s["tp"] += len(ps & gold["sasaran"]); s["fp"] += len(ps - gold["sasaran"])
        s["fn"] += len(gold["sasaran"] - ps)
        if ps != gold["sasaran"]:
            beda.append({"sasaran_lebih": sorted(ps - gold["sasaran"]),
                         "sasaran_kurang": sorted(gold["sasaran"] - ps)})
        if beda:
            kesalahan.append({"id": rid, "code": teks[rid]["code"], "beda": beda})
    n = j["n_gold"]
    j["akurasi"] = round(j["benar"] / n, 4) if n else None
    j["akurasi_ci95"] = wilson(j["benar"], n)
    j["salah_diam_ci95"] = wilson(j["salah_diam"], n)
    npred, ngold = s["tp"] + s["fp"], s["tp"] + s["fn"]
    s["presisi"] = round(s["tp"] / npred, 4) if npred else None
    s["presisi_ci95"] = wilson(s["tp"], npred)
    s["recall"] = round(s["tp"] / ngold, 4) if ngold else None
    s["recall_ci95"] = wilson(s["tp"], ngold)
    return {"n_teks": len(labels), "jarak_konteks": j, "sasaran": s, "kesalahan": kesalahan}


def main(split: str = "dev") -> dict:
    teks = load_teks()
    frozen = (LAB / "FROZEN_KONTEKS_TEST.sha256").read_text().split()[0]
    if hashlib.sha256((LAB / "konteks_test.tsv").read_bytes()).hexdigest() != frozen:
        raise SystemExit("konteks_test.tsv berubah setelah dibekukan!")
    res = {"dibuat_at": datetime.now(timezone.utc).isoformat(),
           "label_oleh": "Asisten AI (Claude), ditulis dan dibekukan sebelum ekstraktor ada; "
                         "perlu tinjauan anggota B.",
           "hash_set_uji": frozen,
           "pengembangan": evaluate(load_label("konteks_dev.tsv"), teks)}
    allj = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    lama = allj.get(KUNCI) or {}
    if split == "semua":
        uji = evaluate(load_label("konteks_test.tsv"), teks)
        if lama.get("uji_akhir") and lama.get("hash_set_uji") == frozen:
            res["uji_akhir"] = lama["uji_akhir"]
            res["uji_akhir_terkini"] = uji
            res["perbaikan_pasca_uji"] = lama.get("perbaikan_pasca_uji", [])
        else:
            res["uji_akhir"] = uji
    elif lama.get("uji_akhir"):
        res["uji_akhir"] = lama["uji_akhir"]
        for k in ("uji_akhir_terkini", "perbaikan_pasca_uji"):
            if k in lama:
                res[k] = lama[k]
    allj[KUNCI] = res
    OUT.write_text(json.dumps(allj, ensure_ascii=False, indent=2), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else "dev")
    for k in ("pengembangan", "uji_akhir", "uji_akhir_terkini"):
        if k in r:
            print(f"== {k}:", json.dumps({x: r[k][x] for x in ("jarak_konteks", "sasaran")}, ensure_ascii=False))
            for e in r[k]["kesalahan"]:
                print("  ", json.dumps(e, ensure_ascii=False))
