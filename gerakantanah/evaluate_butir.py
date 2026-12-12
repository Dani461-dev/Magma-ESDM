"""Evaluasi kategori tindakan bantu (P4) terhadap label manual pada butir rekomendasi.

Pembagian:
  pengembangan = 70 butir acak dari kabupaten selain Garut (butir_dev.tsv). Aturan boleh disetel di sini.
  uji (dibekukan) = 110 butir Garut dari kajian yang BELUM dibaca saat aturan dirancang (butir_test.tsv);
                    label ditulis dan di-hash sebelum aturan dijalankan pada butir mana pun.
Label multi-label ('a|b'); '-' berarti butir tidak masuk kategori mana pun (judul, pengamatan, pernyataan wewenang).
Metrik (mikro, atas pasangan butir-kategori): presisi = benar / semua yang diberikan aturan;
recall = benar / semua yang ada di label. Angka uji resmi ditulis sekali; jalankan berikutnya -> 'uji_akhir_terkini'.
Butir yang kemudian dikenali sebagai pengantar oleh pemecah dikeluarkan dari hitungan dan jumlahnya dicatat.

    python -m gerakantanah.evaluate_butir dev
    python -m gerakantanah.evaluate_butir semua
    python -m gerakantanah.evaluate_butir lembar_ganda   # lembar kosong untuk penilai kedua (D2), tanpa label Claude
    python -m gerakantanah.evaluate_butir kappa          # setelah lembar diisi: kappa Cohen vs label di butir_test.tsv
"""
from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone

from gerakantanah.butir import KATEGORI, kategori_butir, semua_butir
from gunungapi.evaluate import wilson
from gunungapi.evaluate_entitas import LAB, OUT
from lensa.gateway import DB_PATH

KUNCI = "gerakan_tanah_kategori_butir"


def load_label(nama: str) -> dict[str, set[str]]:
    out = {}
    with open(LAB / nama, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            k = r["kategori"].strip()
            out[r["id"]] = set() if k == "-" else set(k.split("|"))
    return out


def cek_beku() -> dict:
    hasil = {}
    for baris in (LAB / "FROZEN_BUTIR_TEST.sha256").read_text(encoding="utf-8").splitlines()[:2]:
        h, n = baris.split(maxsplit=1)
        n = n.lstrip("*").strip()
        asli = hashlib.sha256((LAB / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if asli != h:
            raise SystemExit(f"set uji butir BERUBAH ({n}): evaluasi ditolak")
        hasil[n] = h[:12]
    return hasil


def evaluate(label: dict[str, set[str]], butir: dict[str, dict]) -> dict:
    tp = fp = fn = 0
    per = {k: {"tp": 0, "fp": 0, "fn": 0} for k in KATEGORI}
    tanpa_benar = tanpa_total = persis = n = dikeluarkan = 0
    salah = []
    for i, gold in label.items():
        b = butir.get(i)
        if b is None or b["pengantar"]:
            dikeluarkan += 1
            continue
        n += 1
        pred = set(kategori_butir(b["teks"]))
        persis += pred == gold
        if not gold:
            tanpa_total += 1
            tanpa_benar += not pred
        for k in KATEGORI:
            a, g = k in pred, k in gold
            per[k]["tp"] += a and g
            per[k]["fp"] += a and not g
            per[k]["fn"] += g and not a
        if pred != gold:
            salah.append({"id": i, "label": sorted(gold), "aturan": sorted(pred),
                          "teks": b["teks"][:160]})
    for k, v in per.items():
        tp += v["tp"]; fp += v["fp"]; fn += v["fn"]
    return {"n_butir": n, "dikeluarkan_pengantar": dikeluarkan, "pasangan_label": tp + fn,
            "pasangan_aturan": tp + fp, "benar": tp, "salah_beri": fp, "terlewat": fn,
            "presisi": {"k": tp, "n": tp + fp, "ci95": wilson(tp, tp + fp)},
            "recall": {"k": tp, "n": tp + fn, "ci95": wilson(tp, tp + fn)},
            "persis_sama": {"k": persis, "n": n}, "tanpa_kategori_benar": {"k": tanpa_benar, "n": tanpa_total},
            "per_kategori": per, "kesalahan": salah}


def main(split: str = "dev") -> dict:
    con = sqlite3.connect(DB_PATH)
    butir = {b["id"]: b for b in semua_butir(con)}
    frozen = cek_beku()
    res = {"dibuat_at": datetime.now(timezone.utc).isoformat(), "hash_set_uji": frozen,
           "label_oleh": "Asisten AI (Claude); belum ada label ganda dari manusia, kappa belum dapat dihitung.",
           "label_kategori": "Kategori bantu Lensa, bukan klasifikasi resmi PVMBG",
           "pengembangan": evaluate(load_label("butir_dev.tsv"), butir)}
    allj = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    lama = allj.get(KUNCI) or {}
    if split == "semua":
        uji = evaluate(load_label("butir_test.tsv"), butir)
        if lama.get("uji_akhir") and lama.get("hash_set_uji") == frozen:
            res["uji_akhir"] = lama["uji_akhir"]
            res["uji_akhir_terkini"] = uji
        else:
            res["uji_akhir"] = uji
    elif lama.get("uji_akhir"):
        res["uji_akhir"] = lama["uji_akhir"]
        if "uji_akhir_terkini" in lama:
            res["uji_akhir_terkini"] = lama["uji_akhir_terkini"]
    allj[KUNCI] = res
    OUT.write_text(json.dumps(allj, ensure_ascii=False, indent=2), encoding="utf-8")
    return res


LEMBAR_GANDA = LAB / "butir_lembar_ganda.csv"
N_GANDA = 45


def lembar_ganda() -> None:
    """Contoh 45 butir uji (seed 12), teks saja. Penilai kedua mengisi kolom `kategori` dengan slug dipisah '|',
    atau '-' bila tidak masuk kategori mana pun. Daftar kategori ada di KATEGORI (butir.py)."""
    import random
    ids = sorted(load_label("butir_test.tsv"))
    random.Random(12).shuffle(ids)
    con = sqlite3.connect(DB_PATH)
    butir = {b["id"]: b for b in semua_butir(con)}
    pilih = [i for i in ids if i in butir and not butir[i]["pengantar"]][:N_GANDA]
    with open(LEMBAR_GANDA, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "teks", "kategori"])
        for i in sorted(pilih):
            w.writerow([i, butir[i]["teks"], ""])
    print(f"{len(pilih)} butir -> {LEMBAR_GANDA}\nkategori yang boleh dipakai: {', '.join(KATEGORI)} (atau '-')")


def kappa_ganda() -> dict:
    gold = load_label("butir_test.tsv")
    n = 0
    a, b = [], []
    with open(LEMBAR_GANDA, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            k = r["kategori"].strip()
            if not k:
                raise SystemExit("lembar belum lengkap: isi kolom kategori untuk semua baris")
            l2 = set() if k == "-" else set(k.split("|"))
            if not l2 <= set(KATEGORI):
                raise SystemExit(f"kategori tidak dikenal di {r['id']}: {sorted(l2 - set(KATEGORI))}")
            n += 1
            for kat in KATEGORI:
                a.append(kat in gold[r["id"]])
                b.append(kat in l2)
    po = sum(x == y for x, y in zip(a, b)) / len(a)
    pa, pb = sum(a) / len(a), sum(b) / len(b)
    pe = pa * pb + (1 - pa) * (1 - pb)
    return {"n_butir": n, "n_keputusan": len(a), "kesepakatan": round(po, 3),
            "kappa": round((po - pe) / (1 - pe), 3) if pe != 1 else 1.0,
            "catatan": "kappa atas keputusan biner butir x kategori, antara label Claude dan penilai kedua"}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "lembar_ganda":
        lembar_ganda(); raise SystemExit
    if len(sys.argv) > 1 and sys.argv[1] == "kappa":
        print(json.dumps(kappa_ganda(), ensure_ascii=False, indent=1)); raise SystemExit
    r = main(sys.argv[1] if len(sys.argv) > 1 else "dev")
    for k in ("pengembangan", "uji_akhir", "uji_akhir_terkini"):
        if k in r:
            e = r[k]
            print(f"== {k}: n={e['n_butir']} (keluar {e['dikeluarkan_pengantar']}) presisi {e['presisi']['k']}/{e['presisi']['n']} "
                  f"recall {e['recall']['k']}/{e['recall']['n']} persis {e['persis_sama']['k']}/{e['persis_sama']['n']} "
                  f"tanpa-kategori {e['tanpa_kategori_benar']['k']}/{e['tanpa_kategori_benar']['n']}")
            if k == "pengembangan":
                for x in e["kesalahan"]:
                    print("  ", json.dumps(x, ensure_ascii=False))
