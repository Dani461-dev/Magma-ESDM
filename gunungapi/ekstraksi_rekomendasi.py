"""Ekstraksi field terstruktur dari teks rekomendasi PVMBG (panduan v3.5, W3).

Field:
  jarak_km  : tiap angka jarak, dikonversi ke km, beserta KONTEKS-nya:
              radius            lingkaran di sekitar puncak/kawah ("radius 3 km", "radius radial")
              sektoral          jarak ke arah sektor tertentu ("sejauh 13 km" di sektor tenggara,
                                "radius 3.5 km untuk sektor tenggara")
              sempadan_sungai   jarak dari tepi sungai ("500 meter dari tepi sungai")
              jangkauan_bahaya  jangkauan potensi bahaya ("hingga jarak 17 km", "dapat menjangkau")
  sasaran   : pihak yang disapa rekomendasi, dari kamus tetap.

Gagal-tertutup per field: kalau konteks sebuah jarak tidak dapat ditentukan, butir itu ditandai
yakin=False dan TIDAK boleh ditampilkan sebagai angka terstruktur (tampilkan kalimat asli saja).
Semua keluaran adalah informasi turunan Lensa, bukan informasi resmi PVMBG.
"""
from __future__ import annotations

import json
import re
import sqlite3

from gunungapi.rekomendasi_versi import RE_JARAK
from lensa.gateway import DB_PATH

KONTEKS = ("radius", "sektoral", "sempadan_sungai", "jangkauan_bahaya")

# kata kunci di DEPAN angka; yang paling dekat ke angka menang
_KUNCI_DEPAN = [
    ("sektoral", re.compile(r"\bsektor(?:al)?\b|\barah bukaan\b|\bbukaan kawah\b", re.I)),
    ("radius", re.compile(r"\bradius\b", re.I)),
    ("jangkauan_bahaya", re.compile(
        r"\bberpotensi\b|\bpotensi bahaya\b|\bterlanda\b|\bmenjangkau\b|\bhingga jarak\b", re.I)),
]
# pola di BELAKANG angka yang langsung menentukan konteks
_SEMPADAN = re.compile(r"^\W{0,3}(?:dari\s+)?(?:tepi sungai|sempadan)", re.I)
_SEKTOR_BELAKANG = re.compile(r"^\s*(?:untuk|di)\s+sektor(?:al)?\b|^\s*arah bukaan\b", re.I)
_MENJANGKAU_RADIUS = re.compile(r"\bmenjangkau\s+radius\s*$", re.I)
# Perbaikan pasca-uji (Merapi): kalimat yang dibuka "Potensi bahaya saat ini berupa ..." menjelaskan
# jangkauan bahaya, walau menyebut sektor. Berlaku untuk seluruh butir bernomor itu.
_KALIMAT_POTENSI = re.compile(r"^\s*potensi bahaya\b", re.I)
_BATAS_BUTIR = re.compile(r"(?:^|\s)\d+\.(?!\d)\s*|\(\d+\)|\[\d+\]")
_BATAS_KALIMAT = re.compile(r"(?<=[a-z\)])\.\s+|\s\d+\.\s|\(\d+\)|\[\d+\]")

SASARAN = {
    "masyarakat": r"\bmasyarakat\b",
    "penduduk": r"\bpenduduk\b",
    "pengunjung": r"\bpengunjung\b",
    "wisatawan": r"\bwisatawan\b",
    "pendaki": r"\bpendaki\b",
    "pedagang": r"\bpedagang\b",
    "pengelola wisata": r"\bpengelola wisata\b",
    "pelaku wisata": r"\bpelaku wisata\b",
    "pemerintah daerah": r"\bpemerintah daerah\b",
    "bpbd": r"\bbpbd\b",
}
_RE_SASARAN = {k: re.compile(v, re.I) for k, v in SASARAN.items()}


def _km(nilai: str, satuan: str) -> float:
    v = float(nilai.replace(",", "."))
    return v if satuan.lower() in ("km", "kilometer") else v / 1000


def _konteks(depan: str, belakang: str, kalimat: str = "") -> str | None:
    if _SEMPADAN.search(belakang):
        return "sempadan_sungai"
    if _KALIMAT_POTENSI.search(kalimat):
        return "jangkauan_bahaya"
    if _SEKTOR_BELAKANG.search(belakang):
        return "sektoral"
    if _MENJANGKAU_RADIUS.search(depan):
        return "jangkauan_bahaya"
    terdekat, pos = None, -1
    for nama, rx in _KUNCI_DEPAN:
        for m in rx.finditer(depan):
            if m.end() > pos:
                terdekat, pos = nama, m.end()
    return terdekat


def ekstrak(teks: str) -> dict:
    t = re.sub(r"\s+", " ", teks or "").strip()
    jarak, batas = [], 0
    for m in RE_JARAK.finditer(t):
        # jendela depan: sejak akhir jarak sebelumnya / awal kalimat, maks 80 karakter
        awal = max(batas, m.start() - 80)
        depan = t[awal:m.start()]
        depan = _BATAS_KALIMAT.split(depan)[-1]
        kalimat = _BATAS_BUTIR.split(t[:m.start()])[-1]
        belakang = t[m.end():m.end() + 40]
        k = _konteks(depan, belakang, kalimat)
        jarak.append({"nilai_km": round(_km(m.group(1), m.group(2)), 4), "teks_asli": m.group(0),
                      "konteks": k, "yakin": k is not None,
                      "kutipan": t[max(0, m.start() - 60):m.end() + 40].strip()})
        batas = m.end()
    sasaran = [k for k, rx in _RE_SASARAN.items() if rx.search(t)]
    return {"jarak_km": jarak, "sasaran": sasaran, "turunan": True}


def simpan_field(con: sqlite3.Connection) -> int:
    """Tabel rekomendasi_field: satu baris per field per versi unik rekomendasi."""
    con.execute("DROP TABLE IF EXISTS rekomendasi_field")
    con.execute("""CREATE TABLE rekomendasi_field (
        code TEXT, urutan_versi INTEGER, hash TEXT, field TEXT, urutan INTEGER,
        nilai TEXT, nilai_km REAL, konteks TEXT, yakin INTEGER, kutipan TEXT,
        turunan INTEGER DEFAULT 1, sumber TEXT DEFAULT 'MAGMA Indonesia, PVMBG',
        catatan TEXT DEFAULT 'Informasi turunan Lensa, bukan informasi resmi PVMBG',
        PRIMARY KEY (code, urutan_versi, field, urutan))""")
    n = 0
    for code, urutan, h, teks in con.execute(
            "SELECT code, urutan, hash, teks_verbatim FROM rekomendasi_versi_unik").fetchall():
        e = ekstrak(teks)
        rows = [("jarak_km", i, j["teks_asli"], j["nilai_km"], j["konteks"], int(j["yakin"]), j["kutipan"])
                for i, j in enumerate(e["jarak_km"], 1)]
        rows += [("sasaran", i, s, None, None, 1, None) for i, s in enumerate(e["sasaran"], 1)]
        for r in rows:
            con.execute("""INSERT INTO rekomendasi_field (code, urutan_versi, hash, field, urutan, nilai,
                nilai_km, konteks, yakin, kutipan) VALUES (?,?,?,?,?,?,?,?,?,?)""", (code, urutan, h, *r))
            n += 1
    con.commit()
    return n


if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    print("baris rekomendasi_field:", simpan_field(con))
    for row in con.execute("""SELECT code, urutan_versi, nilai, konteks, yakin FROM rekomendasi_field
            WHERE field='jarak_km' AND code='SMR' AND urutan_versi=(SELECT MAX(urutan) FROM
            rekomendasi_versi_unik WHERE code='SMR')"""):
        print(json.dumps(row, ensure_ascii=False))
