"""Bangun tabel kartu gunung (W6 data) dari arsip VAR yang ter-cache.

Tabel:
  gunung_kartu        : satu baris per gunung (laporan terbaru + rekomendasi verbatim + jendela pembanding)
  gunung_kartu_gempa  : satu baris per kalimat gempa di laporan terbaru (kalimat asli + hasil parse
                        + penjelasan + median/tertinggi sejak status saat ini berlaku)

Aturan:
- Teks status resmi TIDAK disimpan di sini; tampilan wajib mengambilnya dari status_resmi() milik A.
  `status_level_di_laporan` hanya dipakai untuk menentukan jendela pembanding.
- Statistik hanya membandingkan laporan dengan periode yang sama (6 Jam dengan 6 Jam, 24 Jam dengan 24 Jam).
- Jenis gempa yang tidak disebut dalam suatu laporan dihitung 0 kali, kecuali laporan itu punya
  kalimat yang tidak terbaca yakin (laporan dilewati untuk statistik).
- Kalau parse tidak yakin, angka tidak ditampilkan; `tampilkan` = 'kalimat_asli'.
- Tidak ada kata penilaian ("tinggi", "meningkat", "normal") di teks buatan modul ini.
"""
from __future__ import annotations

import json
import re
import sqlite3
import statistics
from datetime import datetime, timezone

from gunungapi.glosarium import penjelasan
from gunungapi.parse_var import parse_laporan
from gunungapi.var_db import iter_var, jenis_laporan
from lensa.gateway import DB_PATH

KARTU_GUNUNG = ["GUN", "PAP", "SMR"]


def periode_teks(item: dict) -> str | None:
    desc = (item.get("share") or {}).get("description") or ""
    m = re.search(r"pukul\s+([\d:]+\s*-\s*[\d:]+\s*\w+)", desc)
    return m.group(1) if m else None


def jendela_status(laporan: list[dict]) -> tuple[int, bool]:
    """Indeks laporan pertama dalam rangkaian status yang sama dengan laporan terbaru.
    Kembalikan (indeks, pasti). pasti=False bila arsip tidak mencapai perubahan status."""
    st = laporan[-1]["gunung_api"].get("status")
    i = len(laporan) - 1
    while i > 0 and laporan[i - 1]["gunung_api"].get("status") == st:
        # jangan melompati celah arsip: rangkaian dianggap putus kalau jarak > 2 hari
        if _hari(laporan[i]) - _hari(laporan[i - 1]) > 2:
            return i, False
        i -= 1
    if i == 0:
        return 0, False
    # perubahan status hanya "pasti" kalau laporan sebelum & sesudahnya berdekatan
    return i, _hari(laporan[i]) - _hari(laporan[i - 1]) <= 2


def _hari(item: dict) -> int:
    return datetime.fromisoformat(item["laporan_terakhir"]["tanggal"]).toordinal()


def bangun(code: str, con: sqlite3.Connection) -> tuple[dict, list[dict]] | None:
    laporan = sorted(iter_var(con, code), key=lambda it: it["laporan_terakhir"]["noticenumber"])
    if not laporan:
        return None
    terbaru = laporan[-1]
    lap = terbaru["laporan_terakhir"]
    idx, pasti = jendela_status(laporan)
    jenis_lap = jenis_laporan(terbaru)
    pembanding = [it for it in laporan[idx:] if jenis_laporan(it) == jenis_lap]

    parsed_pembanding = []
    for it in pembanding:
        ps = parse_laporan((it["laporan_terakhir"].get("gempa") or {}).get("deskripsi"))
        parsed_pembanding.append(ps)

    kartu = {
        "code": code,
        "nama": terbaru["gunung_api"]["nama"],
        "noticenumber": lap["noticenumber"],
        "tanggal": lap["tanggal"],
        "jenis_laporan": jenis_lap,
        "periode": periode_teks(terbaru),
        "status_level_di_laporan": terbaru["gunung_api"].get("status"),
        "rekomendasi_verbatim": lap.get("rekomendasi"),
        "visual_verbatim": (lap.get("visual") or {}).get("deskripsi"),
        "share_url": (terbaru.get("share") or {}).get("url"),
        "foto": (lap.get("visual") or {}).get("foto"),
        "fetched_at": terbaru["_fetched_at"],
        "pembanding_mulai": laporan[idx]["laporan_terakhir"]["tanggal"],
        "pembanding_mulai_pasti": pasti,
        "pembanding_n_laporan": len(pembanding),
        "pembanding_label": (
            f"sejak status saat ini berlaku ({laporan[idx]['laporan_terakhir']['tanggal']})" if pasti
            else f"sejak {laporan[idx]['laporan_terakhir']['tanggal']} (awal arsip Lensa yang tersambung; "
                 f"status saat ini mungkin sudah berlaku sebelum tanggal ini)"),
        "dibuat_at": datetime.now(timezone.utc).isoformat(),
    }

    baris = []
    for urutan, p in enumerate(parse_laporan((lap.get("gempa") or {}).get("deskripsi")), 1):
        r = {"code": code, "noticenumber": lap["noticenumber"], "urutan": urutan,
             "kalimat_asli": p["kalimat"], "jenis": p["jenis"], "jumlah": p["jumlah"],
             "amp_min": p["amp_min"], "amp_max": p["amp_max"], "amp_dominan": p["amp_dominan"],
             "sp_min": p["sp_min"], "sp_max": p["sp_max"],
             "dur_min": p["dur_min"], "dur_max": p["dur_max"],
             "yakin": p["yakin"], "jenis_dikenal": p["jenis_dikenal"],
             "catatan_parser": "; ".join(p["alasan"]) or None,
             "tampilkan": "angka" if p["yakin"] else "kalimat_asli"}
        pj = penjelasan(p["jenis"])
        r["penjelasan"], r["penjelasan_sumber"] = pj["teks"], pj["sumber"]
        r["median_jumlah"] = r["maks_jumlah"] = r["n_pembanding"] = None
        if p["yakin"] and p["jumlah"] is not None:
            nilai = []
            for ps in parsed_pembanding:
                if any(not q["yakin"] for q in ps):
                    continue
                nilai.append(sum(q["jumlah"] or 0 for q in ps if q["jenis"] == p["jenis"]))
            if nilai:
                r["median_jumlah"] = statistics.median(nilai)
                r["maks_jumlah"] = max(nilai)
                r["n_pembanding"] = len(nilai)
        baris.append(r)
    return kartu, baris


def simpan(con: sqlite3.Connection, kartu: dict, baris: list[dict]) -> None:
    con.execute(f"CREATE TABLE IF NOT EXISTS gunung_kartu ({', '.join(f'{k} TEXT' for k in kartu)},"
                f" PRIMARY KEY (code))")
    con.execute(f"CREATE TABLE IF NOT EXISTS gunung_kartu_gempa "
                f"({', '.join(f'{k}' for k in baris[0])}, PRIMARY KEY (code, urutan))" if baris else
                "SELECT 1")
    con.execute("DELETE FROM gunung_kartu WHERE code=?", (kartu["code"],))
    con.execute(f"INSERT INTO gunung_kartu ({','.join(kartu)}) VALUES ({','.join('?' * len(kartu))})",
                [v if not isinstance(v, (dict, list)) else json.dumps(v) for v in kartu.values()])
    if baris:
        con.execute("DELETE FROM gunung_kartu_gempa WHERE code=?", (kartu["code"],))
        for r in baris:
            con.execute(f"INSERT INTO gunung_kartu_gempa ({','.join(r)}) VALUES ({','.join('?' * len(r))})",
                        list(r.values()))
    con.commit()


def teks_kartu(kartu: dict, baris: list[dict]) -> str:
    """Pratinjau teks kartu (tanpa status; status diambil dari status_resmi() saat render)."""
    out = [f"Gunung {kartu['nama']} — [Status resmi dari status_resmi('{kartu['code']}')]",
           f"Laporan {kartu['jenis_laporan']} {kartu['tanggal']} pukul {kartu['periode']} "
           f"(no. {kartu['noticenumber']})",
           "Sumber: MAGMA Indonesia, PVMBG", "", "Yang diminta PVMBG (kutipan asli):",
           kartu["rekomendasi_verbatim"] or "-", ""]
    for r in baris:
        if r["tampilkan"] == "angka" and r["jumlah"] is not None:
            out.append(f"{r['jenis']}: {r['jumlah']} kali")
        else:
            out.append(f"Kalimat asli: {r['kalimat_asli'].strip()}")
        if r["penjelasan"]:
            out.append(f"  Artinya: {r['penjelasan']} [{r['penjelasan_sumber']}]")
        if r["median_jumlah"] is not None:
            lbl = kartu["pembanding_label"]
            out.append(f"  {lbl[:1].upper() + lbl[1:]}: median {r['median_jumlah']:g} kali, "
                       f"tertinggi {r['maks_jumlah']} kali (dari {r['n_pembanding']} laporan "
                       f"{kartu['jenis_laporan']}).")
    out += ["", "Informasi turunan Lensa (penjelasan & statistik), bukan informasi resmi PVMBG.",
            "Aplikasi ini bukan kanal peringatan resmi PVMBG."]
    return "\n".join(out)


if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    for code in KARTU_GUNUNG:
        res = bangun(code, con)
        if not res:
            print(code, ": belum ada data")
            continue
        simpan(con, *res)
        print("=" * 70)
        print(teks_kartu(*res))
