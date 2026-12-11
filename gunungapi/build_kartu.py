"""Bangun tabel kartu gunung dari arsip VAR yang ter-cache.

Tabel:
  gunung_kartu        : satu baris per gunung (laporan terbaru + rekomendasi verbatim)
  gunung_kartu_gempa  : satu baris per kalimat gempa di laporan terbaru:
                        KALIMAT ASLI + penjelasan istilah (glosarium)

Panduan v3.5: angka gempa cukup ditampilkan sebagai kalimat asli + glosarium.
Statistik pembanding (median/tertinggi) DICORET dan tidak dihitung lagi.
Parser hanya dipakai untuk mengenali jenis gempa agar penjelasan istilahnya bisa dicari.
Teks status resmi tidak disimpan di sini; tampilan wajib memakai status_resmi() milik A.
"""
from __future__ import annotations

import re
import sqlite3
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


def bangun(code: str, con: sqlite3.Connection) -> tuple[dict, list[dict]] | None:
    laporan = sorted(iter_var(con, code), key=lambda it: it["laporan_terakhir"]["noticenumber"])
    if not laporan:
        return None
    terbaru = laporan[-1]
    lap = terbaru["laporan_terakhir"]
    kartu = {
        "code": code,
        "nama": terbaru["gunung_api"]["nama"],
        "noticenumber": lap["noticenumber"],
        "tanggal": lap["tanggal"],
        "jenis_laporan": jenis_laporan(terbaru),
        "periode": periode_teks(terbaru),
        "rekomendasi_verbatim": lap.get("rekomendasi"),
        "visual_verbatim": (lap.get("visual") or {}).get("deskripsi"),
        "share_url": (terbaru.get("share") or {}).get("url"),
        "foto": (lap.get("visual") or {}).get("foto"),
        "fetched_at": terbaru["_fetched_at"],
        "dibuat_at": datetime.now(timezone.utc).isoformat(),
    }
    baris = []
    for urutan, p in enumerate(parse_laporan((lap.get("gempa") or {}).get("deskripsi")), 1):
        pj = penjelasan(p["jenis"] if p["yakin"] else None)
        baris.append({"code": code, "noticenumber": lap["noticenumber"], "urutan": urutan,
                      "kalimat_asli": p["kalimat"].strip(), "jenis": p["jenis"] if p["yakin"] else None,
                      "penjelasan": pj["teks"], "penjelasan_sumber": pj["sumber"]})
    return kartu, baris


def simpan(con: sqlite3.Connection, kartu: dict, baris: list[dict]) -> None:
    con.execute("DROP TABLE IF EXISTS gunung_kartu_tmp")
    con.execute(f"CREATE TABLE IF NOT EXISTS gunung_kartu ({', '.join(kartu)}, PRIMARY KEY (code))")
    con.execute("""CREATE TABLE IF NOT EXISTS gunung_kartu_gempa (code, noticenumber, urutan,
        kalimat_asli, jenis, penjelasan, penjelasan_sumber, PRIMARY KEY (code, urutan))""")
    con.execute("DELETE FROM gunung_kartu WHERE code=?", (kartu["code"],))
    con.execute(f"INSERT INTO gunung_kartu ({','.join(kartu)}) VALUES ({','.join('?' * len(kartu))})",
                list(kartu.values()))
    con.execute("DELETE FROM gunung_kartu_gempa WHERE code=?", (kartu["code"],))
    for r in baris:
        con.execute(f"INSERT INTO gunung_kartu_gempa ({','.join(r)}) VALUES ({','.join('?' * len(r))})",
                    list(r.values()))
    con.commit()


def teks_kartu(kartu: dict, baris: list[dict]) -> str:
    """Pratinjau teks kartu (status diambil dari status_resmi() saat render)."""
    out = [f"Gunung {kartu['nama']} — [Status resmi dari status_resmi('{kartu['code']}')]",
           f"Laporan {kartu['jenis_laporan']} {kartu['tanggal']} pukul {kartu['periode']} "
           f"(no. {kartu['noticenumber']})",
           "Sumber: MAGMA Indonesia, PVMBG", "", "Yang diminta PVMBG (kutipan asli):",
           kartu["rekomendasi_verbatim"] or "-", "", "Kegempaan (kutipan asli laporan):"]
    for r in baris:
        out.append(f"- {r['kalimat_asli']}")
        if r["penjelasan"]:
            out.append(f"  {r['jenis']}: {r['penjelasan']} [{r['penjelasan_sumber']}]")
    out += ["", "Aplikasi ini bukan kanal peringatan resmi PVMBG."]
    return "\n".join(out)


if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    con.execute("DROP TABLE IF EXISTS gunung_kartu")
    con.execute("DROP TABLE IF EXISTS gunung_kartu_gempa")
    for code in KARTU_GUNUNG:
        res = bangun(code, con)
        if not res:
            print(code, ": belum ada data")
            continue
        simpan(con, *res)
        print("=" * 70)
        print(teks_kartu(*res))
