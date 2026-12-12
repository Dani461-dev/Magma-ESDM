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
    python -m gerakantanah.kasus_mirip_eval excel                              # buat kasus_mirip_penilai1.xlsx dan ..._penilai2.xlsx
    python -m gerakantanah.kasus_mirip_eval gabung penilai1.xlsx penilai2.xlsx # (juga menerima .csv), masing-masing isi 1 kolom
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


PETUNJUK = [
    "Beri nilai pada kolom 'nilai' (kolom paling kanan) untuk SETIAP baris: 1 atau 0.",
    "1 = kandidat adalah jenis gerakan tanah yang sama dengan kueri (longsor, aliran bahan rombakan, rayapan, amblesan, dst.)",
    "    dengan pemicu atau kondisi yang sebanding, sehingga rekomendasi PVMBG-nya layak dibaca untuk kueri.",
    "0 = jenisnya berbeda, atau kondisinya jelas berbeda.",
    "Bandingkan kolom kueri_kejadian dengan kandidat_kejadian. Baris dengan warna sama = satu kueri.",
    "Kerjakan sendiri, tanpa berdiskusi dan tanpa melihat berkas penilai lain. Jangan menambah/menghapus/mengurutkan ulang baris.",
    "Simpan, tutup Excel, lalu serahkan berkasnya.",
]


def excel() -> None:
    """Satu berkas Excel per penilai, hanya berisi kolom nilainya sendiri (independen)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    with open(LEMBAR, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    kolom = ["kueri_id", "kueri_kabupaten", "kueri_kejadian", "kandidat_id", "kandidat_kabupaten", "kandidat_kejadian"]
    lebar = {"kueri_id": 9, "kueri_kabupaten": 18, "kueri_kejadian": 60, "kandidat_id": 14, "kandidat_kabupaten": 18,
             "kandidat_kejadian": 60, "nilai": 9}
    for n in (1, 2):
        wb = Workbook()
        ws = wb.active
        ws.title = "Penilaian"
        ws.append(kolom + ["nilai"])
        urut = []
        for r in rows:
            if r["kueri_id"] not in urut:
                urut.append(r["kueri_id"])
            ws.append([r[k] for k in kolom] + [None])
        warna = ["FFFFFF", "EDEDED"]
        for i in range(1, 8):
            c = ws.cell(row=1, column=i)
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor="D9E1F2")
            ws.column_dimensions[c.column_letter].width = lebar[c.value]
        for rr in range(2, ws.max_row + 1):
            abu = warna[urut.index(ws.cell(row=rr, column=1).value) % 2]
            for i in range(1, 8):
                c = ws.cell(row=rr, column=i)
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.fill = PatternFill("solid", fgColor="FFF2CC" if i == 7 else abu)
        ws.freeze_panes = "A2"
        dv = DataValidation(type="list", formula1='"0,1"', allow_blank=True, showErrorMessage=True,
                            errorTitle="Isian tidak valid", error="Pilih 0 atau 1.")
        ws.add_data_validation(dv)
        dv.add(f"G2:G{ws.max_row}")
        pt = wb.create_sheet("Petunjuk", 0)
        pt.column_dimensions["A"].width = 130
        for t in [f"PENILAI {n}: kasus mirip (presisi@3)"] + [""] + PETUNJUK:
            pt.append([t])
        pt["A1"].font = Font(bold=True, size=13)
        out = DIR / f"kasus_mirip_penilai{n}.xlsx"
        wb.save(out)
        print(f"{len(rows)} pasang -> {out}")


def _baca_penilaian(path: str, kolom: str) -> dict[tuple[str, str], str]:
    """CSV (kolom nilai_1/nilai_2) atau Excel (kolom 'nilai'). Nilai harus 0 atau 1 di SEMUA baris."""
    if path.lower().endswith(".xlsx"):
        from openpyxl import load_workbook
        ws = load_workbook(path, data_only=True)["Penilaian"]
        baris = list(ws.iter_rows(values_only=True))
        kop = [str(c) for c in baris[0]]
        rows = [dict(zip(kop, r)) for r in baris[1:] if any(v is not None for v in r)]
        nilai_kol = "nilai"
    else:
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        nilai_kol = kolom
    out = {}
    for r in rows:
        v = r[nilai_kol]
        v = "" if v is None else str(int(v)) if isinstance(v, (int, float)) and v == int(v) else str(v).strip()
        if v not in ("0", "1"):
            raise SystemExit(f"{path}: kolom nilai harus 0 atau 1 di setiap baris (kosong/salah di {r['kueri_id']}/{r['kandidat_id']})")
        out[(r["kueri_id"], r["kandidat_id"])] = v
    return out


def gabung(berkas1: str, berkas2: str) -> None:
    """Penilai 1 mengisi `nilai_1` pada salinannya, penilai 2 mengisi `nilai_2` pada salinannya (tanpa saling melihat).
    Perintah ini menyalin kedua kolom ke lembar utama dan menolak jika baris tidak sama atau nilai bukan 0/1."""
    n1, n2 = _baca_penilaian(berkas1, "nilai_1"), _baca_penilaian(berkas2, "nilai_2")
    with open(LEMBAR, encoding="utf-8", newline="") as f:
        utama = list(csv.DictReader(f))
        kolom = list(utama[0])
    kunci = {(r["kueri_id"], r["kandidat_id"]) for r in utama}
    if set(n1) != kunci or set(n2) != kunci:
        raise SystemExit("baris di salinan penilai tidak sama dengan lembar utama; jangan menambah/menghapus/mengurutkan ulang baris")
    for r in utama:
        k = (r["kueri_id"], r["kandidat_id"])
        r["nilai_1"], r["nilai_2"] = n1[k], n2[k]
    with open(LEMBAR, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=kolom)
        w.writeheader()
        w.writerows(utama)
    print(f"{len(utama)} pasang digabung ke {LEMBAR}; sekarang jalankan: hitung")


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
    elif cmd == "excel":
        excel()
    elif cmd == "gabung" and len(sys.argv) > 3:
        gabung(sys.argv[2], sys.argv[3])
    elif cmd == "hitung":
        print(json.dumps(hitung(), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
