"""Lembar review label buatan AI oleh manusia (gempa dan entitas rekomendasi).

  python scripts/review_manual.py gempa [N] [SEED]     # N kalimat gempa acak (bawaan 30, seed 12)
  python scripts/review_manual.py entitas [N] [SEED]   # N teks rekomendasi acak (bawaan 20; maksimum 32)
  python scripts/review_manual.py excel gempa|entitas  # ubah lembar CSV menjadi .xlsx yang enak dibaca
  python scripts/review_manual.py hitung gempa|entitas # hitung hasil setelah lembar diisi (membaca .xlsx bila ada)

Lembar ditulis ke data/labels/review_<jenis>.csv. Lembar SENGAJA tidak memuat keluaran parser: penilai menilai
label dari kalimat/teksnya saja. Kolom yang diisi penilai: `setuju` (ya/tidak), `label_benar` (bila tidak), `catatan`.
Hasil dicatat manual di docs/EVALUATION.md (bagian 4 untuk gempa, bagian 7.1 untuk entitas).
"""
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

LAB = ROOT / "data" / "labels"
KOLOM = ["id", "teks", "label", "setuju", "label_benar", "catatan"]


def _baca(nama):
    with open(LAB / nama, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _rentang(a, b, satuan):
    if not a and not b:
        return None
    return f"{a}{satuan}" if a == b or not b else f"{a}-{b}{satuan}"


def label_gempa_teks(r):
    bagian = [f"jenis = {r['jenis']}" if r.get("jenis") else "jenis = (tidak ada)",
              f"jumlah = {r['jumlah']}" if r.get("jumlah") else None,
              "amplitudo = " + (_rentang(r["amp_min"], r["amp_max"], " mm") or "tidak disebut"),
              "S-P = " + (_rentang(r["sp_min"], r["sp_max"], " detik") or "tidak disebut"),
              "durasi = " + (_rentang(r["dur_min"], r["dur_max"], " detik") or "tidak disebut")]
    if r.get("amp_dominan"):
        bagian.append(f"amplitudo dominan = {r['amp_dominan']} mm")
    if r.get("nihil") == "1":
        bagian.append("NIHIL (tidak ada gempa)")
    return "; ".join(b for b in bagian if b)


def buat_gempa(n=30, seed=12):
    kal = {}
    with open(LAB / "kalimat_sampel.jsonl", encoding="utf-8") as f:
        for d in map(json.loads, f):
            kal[d["id"]] = d["kalimat"]
    rows = [r for r in _baca("label_dev.tsv") + _baca("label_test.tsv") if r["id"] in kal]
    random.Random(seed).shuffle(rows)
    pilih = sorted(rows[:n], key=lambda r: r["id"])
    return [{"id": r["id"], "teks": kal[r["id"]], "label": label_gempa_teks(r), "setuju": "", "label_benar": "",
             "catatan": ""} for r in pilih]


def buat_entitas(n=20, seed=12):
    teks = {}
    with open(LAB / "rekomendasi_unik.jsonl", encoding="utf-8") as f:
        for d in map(json.loads, f):
            teks[d["id"]] = d["teks"]
    rows = _baca("entitas_dev.tsv") + _baca("entitas_test.tsv")
    random.Random(seed).shuffle(rows)
    pilih = sorted(rows[:n], key=lambda r: r["id"])
    out = []
    for r in pilih:
        lab = " | ".join(f"{k} = {r[k] or '(kosong)'}" for k in ("jarak", "arah", "sungai"))
        out.append({"id": r["id"], "teks": " ".join(teks[r["id"]].split()), "label": lab, "setuju": "",
                    "label_benar": "", "catatan": ""})
    return out


def tulis(jenis, rows):
    p = LAB / f"review_{jenis}.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} baris -> {p}")


def ke_excel(jenis):
    """Lembar CSV -> .xlsx: kolom lebar, teks membungkus, judul beku, kolom isian diwarnai, `setuju` berupa pilihan."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    with open(LAB / f"review_{jenis}.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    wb = Workbook()
    ws = wb.active
    ws.title = f"review_{jenis}"
    for r in rows:
        ws.append(r)
    lebar = {"id": 8, "teks": 70, "label": 60, "setuju": 11, "label_benar": 40, "catatan": 40}
    isian = PatternFill("solid", fgColor="FFF2CC")
    for i, nama in enumerate(rows[0], 1):
        col = ws.cell(row=1, column=i).column_letter
        ws.column_dimensions[col].width = lebar.get(nama, 30)
        ws.cell(row=1, column=i).font = Font(bold=True)
        ws.cell(row=1, column=i).fill = PatternFill("solid", fgColor="D9E1F2")
        for r in range(2, ws.max_row + 1):
            c = ws.cell(row=r, column=i)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if nama in ("setuju", "label_benar", "catatan"):
                c.fill = isian
    ws.freeze_panes = "B2"
    kol = rows[0].index("setuju") + 1
    huruf = ws.cell(row=1, column=kol).column_letter
    dv = DataValidation(type="list", formula1='"ya,tidak"', allow_blank=True, showErrorMessage=True,
                        errorTitle="Isian tidak valid", error="Pilih ya atau tidak.")
    ws.add_data_validation(dv)
    dv.add(f"{huruf}2:{huruf}{ws.max_row}")
    p = LAB / f"review_{jenis}.xlsx"
    wb.save(p)
    print(f"{ws.max_row - 1} baris -> {p}")


def _baca_lembar(jenis):
    x = LAB / f"review_{jenis}.xlsx"
    if x.exists():                                   # penilai mengisi versi Excel
        from openpyxl import load_workbook
        ws = load_workbook(x, data_only=True).active
        baris = list(ws.iter_rows(values_only=True))
        kol = [str(c) for c in baris[0]]
        return [{k: ("" if v is None else str(v)) for k, v in zip(kol, r)} for r in baris[1:]
                if any(v is not None for v in r)]
    with open(LAB / f"review_{jenis}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def hitung(jenis):
    rows = _baca_lembar(jenis)
    kosong = [r["id"] for r in rows if r["setuju"].strip().lower() not in ("ya", "tidak")]
    if kosong:
        raise SystemExit(f"{len(kosong)} baris belum diisi (kolom setuju harus 'ya' atau 'tidak'): {kosong[:8]}")
    tidak = [r for r in rows if r["setuju"].strip().lower() == "tidak"]
    print(f"{jenis}: {len(rows)} dinilai, setuju {len(rows) - len(tidak)}, TIDAK setuju {len(tidak)}")
    for r in tidak:
        print(f"  {r['id']}: label  = {r['label']}\n         benar? = {r['label_benar'] or '(belum ditulis)'}\n"
              f"         catatan= {r['catatan']}")
    print("\nCatat angka ini di docs/EVALUATION.md; jangan ubah file label beku, tulis koreksi sebagai catatan.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    n = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    if cmd == "gempa":
        tulis("gempa", buat_gempa(n or 30, seed))
    elif cmd == "entitas":
        tulis("entitas", buat_entitas(n or 20, seed))
    elif cmd == "excel" and len(sys.argv) > 2:
        ke_excel(sys.argv[2])
    elif cmd == "hitung" and len(sys.argv) > 2:
        hitung(sys.argv[2])
    else:
        print(__doc__)
