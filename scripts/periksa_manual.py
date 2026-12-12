"""Bahan pemeriksaan manual untuk anggota B.

  python scripts/periksa_manual.py konteks            # label bentuk+makna Merapi (R08, R11, R12) vs ekstraktor
  python scripts/periksa_manual.py kajian [N] [SEED]  # N kajian acak (bawaan 20) untuk dicocokkan dengan MAGMA

Hasil pemeriksaan dicatat manual di docs/EVALUATION.md (bagian 4 untuk label, bagian 9 untuk kajian).
"""
import csv
import json
import random
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from gunungapi.ekstraksi_rekomendasi import ekstrak  # noqa: E402
from gunungapi.evaluate_entitas import load_teks  # noqa: E402


def konteks(ids=("R08", "R11", "R12")):
    teks = load_teks()
    with open(ROOT / "data/labels/konteks_v2_dev.tsv", encoding="utf-8") as f:
        gold = {r["id"]: r["jarak"] for r in csv.DictReader(f, delimiter="\t")}
    for rid in ids:
        e = ekstrak(teks[rid]["teks"])
        print("=" * 80)
        print(rid, teks[rid]["code"], "\nTEKS:", " ".join(teks[rid]["teks"].split()))
        print("\nLABEL  nilai:bentuk:makna :", gold[rid])
        print("EKSTRAKTOR SEKARANG       :", "|".join(
            f"{j['nilai_km']:g}:{j['bentuk']}:{j['makna'] or '-'}" for j in e["jarak_km"]))
        for j in e["jarak_km"]:
            print(f"   {j['nilai_km']:g} km  sektor={j['sektor']}  sungai={j['sungai']}  batas={j['batas']}")
        print("Pertanyaan per angka: bentuk wilayahnya radius (semua arah) atau sektoral (satu arah/sungai)?")
        print("              makna: larangan, potensi_bahaya, pembolehan, atau tidak dinyatakan?")


def kajian(n=20, seed=12):
    con = sqlite3.connect(ROOT / "data/snapshot.sqlite")
    rows = con.execute("""SELECT id, judul, provinsi, kabupaten_kota, kecamatan, wilayah_sumber,
        lahan_relokasi, rekomendasi_sumber, rekomendasi_teks, share_url FROM kajian""").fetchall()
    random.Random(seed).shuffle(rows)
    for i, (kid, judul, prov, kab, kec, ws, rel, rs, rt, url) in enumerate(rows[:n], 1):
        print("=" * 80)
        print(f"[{i}] {url}")
        print("JUDUL      :", judul)
        print(f"WILAYAH    : {kab} | kec. {kec} | {prov}   (sumber: {ws})")
        print("LAHAN RELOKASI:", "ya" if rel else "tidak")
        print(f"REKOMENDASI ({rs}):")
        if rt:
            print("  awal :", rt[:220].replace("\n", " / "))
            print("  akhir:", rt[-220:].replace("\n", " / "))
        else:
            print("  (kosong → UI hanya menampilkan tautan)")
        print("Periksa: wilayah sama dengan judul? potongan rekomendasi mulai dan berakhir di tempat yang benar?")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "konteks":
        konteks()
    elif cmd == "kajian":
        kajian(int(sys.argv[2]) if len(sys.argv) > 2 else 20, int(sys.argv[3]) if len(sys.argv) > 3 else 12)
    else:
        print(__doc__)
