"""Ekstraksi field terstruktur dari teks rekomendasi PVMBG (skema v2: bentuk + makna).

Setiap angka jarak diberi dua penanda yang terpisah:

  bentuk  bentuk wilayah yang dinyatakan teks
            radius            lingkaran di sekeliling puncak/kawah ("radius 3 km dari puncak")
            sektoral          hanya ke satu arah/sektor/sungai ("sektor tenggara ... sejauh 13 km")
            sempadan_sungai   jarak dari tepi sungai ("500 meter dari tepi sungai")
            tidak_dinyatakan  jarak bahaya tanpa bentuk eksplisit ("hingga jarak 17 km dari puncak")
  makna   apa yang dikatakan angka itu
            larangan          batas aktivitas ("tidak beraktivitas dalam ...")
            potensi_bahaya    jangkauan bahaya ("berpotensi terlanda", "dapat menjangkau")
            pembolehan        batas boleh beraktivitas ("dapat beraktivitas seperti biasa di luar ...")
            None              teks tidak menyatakannya

Tambahan per angka: sektor (nama arah), sungai (daftar nama), batas ("maksimal").
Skema v1 mencampur bentuk dan makna dalam satu label (`jangkauan_bahaya`); itu dibuang setelah
tinjauan manusia atas teks Merapi (docs/EVALUATION.md §7.2).

Gagal-tertutup: kalau bentuk tidak dapat ditentukan, butir ditandai yakin=False dan TIDAK boleh
ditampilkan sebagai angka terstruktur (tampilkan kalimat asli saja).
Semua keluaran adalah informasi turunan Lensa, bukan informasi resmi PVMBG.
"""
from __future__ import annotations

import json
import re
import sqlite3

from gunungapi.rekomendasi_versi import RE_JARAK
from lensa.gateway import DB_PATH

BENTUK = ("radius", "sektoral", "sempadan_sungai", "tidak_dinyatakan")
MAKNA = ("larangan", "potensi_bahaya", "pembolehan")

_KUNCI_BENTUK = [
    ("sektoral", re.compile(r"\bsektor(?:al)?\b|\barah bukaan\b|\bbukaan kawah\b", re.I)),
    ("radius", re.compile(r"\bradius\b", re.I)),
]
_SEMPADAN = re.compile(r"^\W{0,3}(?:dari\s+)?(?:tepi sungai|sempadan)", re.I)
_SEKTOR_BELAKANG = re.compile(r"^\s*(?:untuk|di)\s+sektor(?:al)?\b|^\s*arah bukaan\b", re.I)
_MENJANGKAU_RADIUS = re.compile(r"\bmenjangkau\s+radius\s*$", re.I)
_JARAK_BAHAYA = re.compile(r"\bhingga jarak\b|\bsejauh\b|\bmencapai\b|\bjarak\s*$", re.I)

# batas butir bernomor dan batas kalimat; "3.5" (desimal) tidak memecah
_BATAS_BUTIR = re.compile(r"(?:^|\s)\d+\.(?!\d)\s*|\(\d+\)|\[\d+\]")
_BATAS_KALIMAT = re.compile(r"(?<=[a-z\)])\.\s+|\s\d+\.\s|\(\d+\)|\[\d+\]")

# petunjuk makna; yang paling dekat DI DEPAN angka menang
_AKSI = (r"aktivitas|beraktivitas|kegiatan|memasuki|mendekati|mendaki|pendakian|bermalam|berkemah|"
         r"berada|diperbolehkan|menginap|ada aktivitas")
_CUE_MAKNA = [
    ("larangan", re.compile(rf"\b(?:tidak|jangan|dilarang)\b[^.]{{0,80}}?\b(?:{_AKSI})\b", re.I)),
    ("potensi_bahaya", re.compile(
        r"\bberpotensi\b|(?<!daerah )(?<!kawasan )(?<!wilayah )\bpotensi bahaya\b|\bancaman\b|"
        r"\bmenjangkau\b|\bterlanda\b|\brawan\b|\bkewaspadaan\b|\bmewaspadai\b", re.I)),
    ("pembolehan", re.compile(r"(?<!tidak )\b(?:dapat|boleh)\s+beraktivitas\b|(?<!tidak )\bdiperbolehkan\s+(?:beraktivitas|mendaki)",
                              re.I)),
]
_LARANGAN_BELAKANG = re.compile(r"\bagar\s+tidak\b|\btidak\s+ada\s+aktivitas\b", re.I)

_ARAH = (r"(?:utara|selatan|timur\s*laut|barat\s*laut|barat\s*daya|tenggara|timur|barat)")
_RE_ARAH = re.compile(rf"{_ARAH}(?:\s*-\s*{_ARAH})*", re.I)
_RE_SEKTOR_NAMA = re.compile(rf"\bsektor(?:al)?\s+(?:lereng\s+)?({_ARAH}(?:\s*-\s*{_ARAH})*)", re.I)
_RE_SUNGAI = re.compile(
    r"\b(?i:sungai|besuk|kali|curah)\s+([A-Z][\w']+(?:\s*,\s*(?:[Dd]an\s+)?[A-Z][\w']+|\s+[Dd]an\s+[A-Z][\w']+)*)")
_RE_MAKS = re.compile(r"\bmaksimal\s*$", re.I)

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


def _terdekat(pola, teks: str):
    """(nama, posisi_awal) pola yang kemunculan terakhirnya paling dekat ke akhir teks."""
    hasil, pos = None, -1
    for nama, rx in pola:
        for m in rx.finditer(teks):
            if m.start() > pos:
                hasil, pos = nama, m.start()
    return hasil


def _bentuk(depan: str, belakang: str, kalimat: str) -> str | None:
    if _SEMPADAN.search(belakang):
        return "sempadan_sungai"
    if _SEKTOR_BELAKANG.search(belakang):
        return "sektoral"
    if _MENJANGKAU_RADIUS.search(depan):
        return "radius"
    b = _terdekat([(n, re.compile(rx.pattern, rx.flags)) for n, rx in _KUNCI_BENTUK], depan)
    if b:
        return b
    # tidak ada kata kunci di dekat angka: lanjutkan sektor yang disebut sebelumnya di kalimat yang sama
    # ("Pada sektor tenggara meliputi Sungai Woro sejauh 3 km dan Sungai Gendol 5 km")
    if _terdekat(_KUNCI_BENTUK, kalimat) == "sektoral":
        return "sektoral"
    return None


def _makna(kalimat: str, butir: str, belakang: str) -> str | None:
    m = _terdekat(_CUE_MAKNA, kalimat) or _terdekat(_CUE_MAKNA, butir)
    if m:
        return m
    if _LARANGAN_BELAKANG.search(belakang):
        return "larangan"
    return None


def ekstrak(teks: str) -> dict:
    t = re.sub(r"\s+", " ", teks or "").strip()
    cocok = list(RE_JARAK.finditer(t))
    jarak, batas = [], 0
    for i, m in enumerate(cocok):
        awal = max(batas, m.start() - 80)
        depan = _BATAS_KALIMAT.split(t[awal:m.start()])[-1]
        butir = _BATAS_BUTIR.split(t[:m.start()])[-1]
        kalimat = _BATAS_KALIMAT.split(butir)[-1]
        belakang = t[m.end():m.end() + 40]
        berikut = cocok[i + 1].start() if i + 1 < len(cocok) else m.end() + 150
        belakang_panjang = _BATAS_KALIMAT.split(t[m.end():berikut])[0]

        bentuk = _bentuk(depan, belakang, kalimat)
        makna = _makna(kalimat, butir, belakang)
        if bentuk is None and makna == "potensi_bahaya" and _JARAK_BAHAYA.search(depan):
            bentuk = "tidak_dinyatakan"

        sektor = None
        if bentuk == "sektoral":
            n = _RE_SEKTOR_NAMA.search(belakang) if _SEKTOR_BELAKANG.search(belakang) else None
            if n is None:
                semua = list(_RE_SEKTOR_NAMA.finditer(kalimat))
                n = semua[-1] if semua else None
            if n is None:
                a = _RE_ARAH.findall(depan)
                sektor = a[-1].lower() if a else None
            else:
                sektor = re.sub(r"\s+", " ", n.group(1).lower())
        sungai: list[str] = []
        if bentuk in ("sektoral", "sempadan_sungai"):
            urutan = (belakang_panjang, depan) if re.match(r"\s*ke arah\b", belakang_panjang, re.I) \
                else (depan, belakang_panjang)
            for sumber in urutan:
                ketemu = _RE_SUNGAI.findall(sumber)
                if ketemu:
                    sungai = [x for x in re.split(r"\s*,\s*|\s+[Dd]an\s+", ketemu[-1] if sumber is depan
                                                  else ketemu[0]) if x]
                    sungai = [re.sub(r"^[Dd]an\s+", "", x) for x in sungai]
                    break
        jarak.append({
            "nilai_km": round(_km(m.group(1), m.group(2)), 4), "teks_asli": m.group(0),
            "bentuk": bentuk, "makna": makna, "sektor": sektor, "sungai": sungai,
            "batas": "maksimal" if _RE_MAKS.search(depan) else None,
            "yakin": bentuk is not None,
            "kutipan": t[max(0, m.start() - 60):m.end() + 40].strip()})
        batas = m.end()
    sasaran = [k for k, rx in _RE_SASARAN.items() if rx.search(t)]
    return {"jarak_km": jarak, "sasaran": sasaran, "turunan": True}


def simpan_field(con: sqlite3.Connection) -> int:
    """Tabel rekomendasi_field: satu baris per field per versi unik rekomendasi."""
    con.execute("DROP TABLE IF EXISTS rekomendasi_field")
    con.execute("""CREATE TABLE rekomendasi_field (
        code TEXT, urutan_versi INTEGER, hash TEXT, field TEXT, urutan INTEGER,
        nilai TEXT, nilai_km REAL, bentuk TEXT, makna TEXT, sektor TEXT, sungai_json TEXT, batas TEXT,
        yakin INTEGER, kutipan TEXT,
        turunan INTEGER DEFAULT 1, sumber TEXT DEFAULT 'MAGMA Indonesia, PVMBG',
        catatan TEXT DEFAULT 'Informasi turunan Lensa, bukan informasi resmi PVMBG',
        PRIMARY KEY (code, urutan_versi, field, urutan))""")
    n = 0
    for code, urutan, h, teks in con.execute(
            "SELECT code, urutan, hash, teks_verbatim FROM rekomendasi_versi_unik").fetchall():
        e = ekstrak(teks)
        rows = [("jarak_km", i, j["teks_asli"], j["nilai_km"], j["bentuk"], j["makna"], j["sektor"],
                 json.dumps(j["sungai"], ensure_ascii=False), j["batas"], int(j["yakin"]), j["kutipan"])
                for i, j in enumerate(e["jarak_km"], 1)]
        rows += [("sasaran", i, s, None, None, None, None, None, None, 1, None)
                 for i, s in enumerate(e["sasaran"], 1)]
        for r in rows:
            con.execute("""INSERT INTO rekomendasi_field (code, urutan_versi, hash, field, urutan, nilai,
                nilai_km, bentuk, makna, sektor, sungai_json, batas, yakin, kutipan)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (code, urutan, h, *r))
            n += 1
    con.commit()
    return n


if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    print("baris rekomendasi_field:", simpan_field(con))
    for row in con.execute("""SELECT code, urutan_versi, nilai, bentuk, makna, sektor, sungai_json, yakin
            FROM rekomendasi_field WHERE field='jarak_km' AND code='SMR' AND urutan_versi=(SELECT MAX(urutan)
            FROM rekomendasi_versi_unik WHERE code='SMR')"""):
        print(json.dumps(row, ensure_ascii=False))
