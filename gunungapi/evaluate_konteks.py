"""Evaluasi ekstraksi jarak (nilai + bentuk + makna) dan sasaran terhadap label manual, skema v2.

Pembagian:
  pengembangan v2 = 32 teks R01-R32 (Semeru, Guntur, Papandayan, Lewotolok, Sinabung, Merapi).
                    Semuanya sudah pernah dilihat ekstraktor v1; label Merapi sudah ditinjau manusia.
  uji v2 (dibekukan) = 24 teks N01-N24 dari 23 gunung lain, ditarik 12 Des 2026 dan diberi label
                    SEBELUM ekstraktor v2 ditulis; hash di FROZEN_KONTEKS_V2_TEST.sha256.

Tiap butir jarak dibandingkan menurut urutan kemunculan:
  benar       : nilai, bentuk, dan makna sama, ekstraktor yakin
  abstain     : ekstraktor tidak yakin (bentuk tidak diketahui); butir disembunyikan
  salah_diam  : ekstraktor yakin tetapi salah (kesalahan berbahaya)
Label makna "-" berarti teks tidak menyatakan makna (ekstraktor harus mengeluarkan None).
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

KUNCI = "gunung_api_konteks_v2"
KUNCI_V1 = "gunung_api_konteks_rekomendasi"
BARU = LAB / "rekomendasi_baru.jsonl"


def load_teks_semua() -> dict:
    teks = dict(load_teks())
    for line in BARU.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        teks[d["id"]] = {"code": d["code"], "teks": d["teks"]}
    return teks


def load_label(name: str) -> dict[str, dict]:
    out = {}
    with open(LAB / name, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            jk = []
            for x in (r["jarak"] or "").split("|"):
                if x:
                    v, b, m = x.split(":")
                    jk.append((float(v), b, None if m == "-" else m))
            out[r["id"]] = {"jarak": jk, "sasaran": {x for x in (r["sasaran"] or "").split("|") if x}}
    return out


def _fmt(v, b, m) -> str:
    return f"{v:g}:{b}:{m or '-'}"


def evaluate(labels: dict, teks: dict) -> dict:
    j = {"n_gold": 0, "n_pred": 0, "benar": 0, "abstain": 0, "salah_diam": 0,
         "bentuk_benar": 0, "makna_benar": 0}
    s = {"tp": 0, "fp": 0, "fn": 0}
    kesalahan = []
    for rid, gold in labels.items():
        e = ekstrak(teks[rid]["teks"])
        pred = [(x["nilai_km"], x["bentuk"], x["makna"], x["yakin"]) for x in e["jarak_km"]]
        j["n_gold"] += len(gold["jarak"]); j["n_pred"] += len(pred)
        beda = []
        if len(pred) != len(gold["jarak"]):
            beda.append({"jumlah_pred": len(pred), "jumlah_gold": len(gold["jarak"])})
        for i, (gv, gb, gm) in enumerate(gold["jarak"]):
            if i >= len(pred):
                beda.append({"butir": i + 1, "gold": _fmt(gv, gb, gm), "pred": None})
                continue
            pv, pb, pm, yakin = pred[i]
            if not yakin:
                j["abstain"] += 1
                beda.append({"butir": i + 1, "gold": _fmt(gv, gb, gm), "pred": "tidak_yakin"})
                continue
            j["bentuk_benar"] += int(pb == gb)
            j["makna_benar"] += int(pm == gm)
            if abs(pv - gv) < 1e-9 and pb == gb and pm == gm:
                j["benar"] += 1
            else:
                j["salah_diam"] += 1
                beda.append({"butir": i + 1, "gold": _fmt(gv, gb, gm), "pred": _fmt(pv, pb, pm)})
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
    return {"n_teks": len(labels), "jarak": j, "sasaran": s, "kesalahan": kesalahan}


def cek_beku() -> str:
    baris = (LAB / "FROZEN_KONTEKS_V2_TEST.sha256").read_text(encoding="utf-8").splitlines()
    for b in baris[:2]:
        h, nama = b.split(maxsplit=1)
        nama = nama.strip().lstrip("*")
        if hashlib.sha256((LAB / nama).read_bytes()).hexdigest() != h:
            raise SystemExit(f"{nama} berubah setelah dibekukan!")
    return baris[0].split()[0]


def main(split: str = "dev") -> dict:
    teks = load_teks_semua()
    frozen = cek_beku()
    res = {"dibuat_at": datetime.now(timezone.utc).isoformat(),
           "label_oleh": "Asisten AI (Claude); label Merapi R08/R11/R12 mengikuti tinjauan manusia 12 Des 2026. "
                         "Label uji v2 ditulis dan dibekukan sebelum ekstraktor v2 ditulis.",
           "hash_set_uji": frozen,
           "pengembangan": evaluate(load_label("konteks_v2_dev.tsv"), teks)}
    allj = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    lama = allj.get(KUNCI) or {}
    if split == "semua":
        uji = evaluate(load_label("konteks_v2_test.tsv"), teks)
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
            print(f"== {k}:", json.dumps({x: r[k][x] for x in ("jarak", "sasaran")}, ensure_ascii=False))
            for e in r[k]["kesalahan"]:
                print("  ", json.dumps(e, ensure_ascii=False))
