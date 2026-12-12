"""Gazetir desa (panduan v3.5, P8): cari desa/kelurahan dengan kode wilayah Kemendagri.

Sumber kode dan nama: berkas `db/wilayah.sql` dari repositori cahyadsn/wilayah (lisensi MIT), yang
mengikuti Kepmendagri tentang kode wilayah (nomor dan tahun tertulis di kepala berkas dan disalin ke
`sumber_catatan`). Endpoint wilayah MAGMA hanya sampai kecamatan, jadi tingkat desa datang dari sini.

Titik acuan desa TIDAK ada di berkas ini. Selama belum ada sumber berlisensi jelas (rencananya
OpenStreetMap `place=village|hamlet`), `titik_acuan` berisi None dan `titik_status` berisi
"belum_tersedia". Lensa tidak mengarang koordinat desa dan tidak memakai titik tengah kecamatan
sebagai pengganti.

    python -m lensa.gazetir muat            # baca data/gazetir/wilayah.sql ke snapshot.sqlite
    python -m lensa.gazetir cari "kota kulon" 32.05
"""
from __future__ import annotations

import difflib
import re
import sqlite3
import sys
from pathlib import Path

from lensa.gateway import DB_PATH

SQL_PATH = Path("data/gazetir/wilayah.sql")
SUMBER = "Kode wilayah Kementerian Dalam Negeri, via cahyadsn/wilayah (MIT)"
LABEL = "Informasi turunan Lensa, bukan informasi resmi PVMBG"
_RE_BARIS = re.compile(r"\('(\d{2}(?:\.\d{2}){0,2}(?:\.\d{4})?)','((?:[^']|'')*)'\)")
_RE_CATATAN = re.compile(r"note\s*:\s*(.+)")
_PANJANG = {2: "provinsi", 5: "kabupaten_kota", 8: "kecamatan", 13: "desa"}
_KATA_UMUM = {"desa", "kelurahan", "kel", "kecamatan", "kec", "kabupaten", "kab", "kota", "dusun", "kampung"}


def norm(s: str) -> str:
    s = re.sub(r"[^a-z0-9 ]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def norm_cari(s: str) -> str:
    return " ".join(w for w in norm(s).split() if w not in _KATA_UMUM)


def parse_sql(teks: str) -> tuple[list[tuple[str, str]], str]:
    baris = [(k, n.replace("''", "'")) for k, n in _RE_BARIS.findall(teks)]
    m = _RE_CATATAN.search(teks[:2000])
    return baris, (m.group(1).strip() if m else "")


def siapkan(con: sqlite3.Connection) -> None:
    con.executescript("""
        CREATE TABLE IF NOT EXISTS gazetir (
            kode TEXT PRIMARY KEY, nama TEXT NOT NULL, nama_norm TEXT NOT NULL, tingkat TEXT NOT NULL,
            kode_kec TEXT, kode_kab TEXT, kode_prov TEXT, lat REAL, lon REAL, titik_sumber TEXT);
        CREATE INDEX IF NOT EXISTS ix_gazetir_nama ON gazetir(nama_norm);
        CREATE INDEX IF NOT EXISTS ix_gazetir_kab ON gazetir(kode_kab);
        CREATE TABLE IF NOT EXISTS gazetir_meta (k TEXT PRIMARY KEY, v TEXT);
    """)


def muat(con: sqlite3.Connection, teks: str) -> dict:
    baris, catatan = parse_sql(teks)
    if len(baris) < 1000:
        raise ValueError(f"berkas wilayah tidak terbaca (hanya {len(baris)} baris); tidak ada yang disimpan")
    siapkan(con)
    rows = []
    for kode, nama in baris:
        tingkat = _PANJANG.get(len(kode))
        if not tingkat:
            continue
        rows.append((kode, nama, norm(nama), tingkat,
                     kode[:8] if len(kode) > 8 else None, kode[:5] if len(kode) > 5 else None, kode[:2], None, None, None))
    # titik acuan yang sudah dimuat dari OSM jangan hilang saat muat ulang
    lama = {k: (la, lo, s) for k, la, lo, s in con.execute(
        "SELECT kode, lat, lon, titik_sumber FROM gazetir WHERE lat IS NOT NULL")}
    con.execute("DELETE FROM gazetir")
    con.executemany("INSERT INTO gazetir VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    for k, (la, lo, s) in lama.items():
        con.execute("UPDATE gazetir SET lat=?, lon=?, titik_sumber=? WHERE kode=?", (la, lo, s, k))
    con.execute("INSERT OR REPLACE INTO gazetir_meta VALUES ('catatan_sumber', ?)", (catatan,))
    con.commit()
    hit = {t: sum(1 for r in rows if r[3] == t) for t in _PANJANG.values()}
    return hit


def _nama_tingkat(con: sqlite3.Connection, kode: str | None) -> str | None:
    if not kode:
        return None
    r = con.execute("SELECT nama FROM gazetir WHERE kode=?", (kode,)).fetchone()
    return r[0] if r else None


def _bentuk(con: sqlite3.Connection, r: tuple, kecocokan: str) -> dict:
    kode, nama, tingkat, kec, kab, prov, lat, lon, ts = r
    ada = lat is not None and lon is not None
    return {"kode": kode, "nama": nama, "tingkat": tingkat, "kecocokan": kecocokan,
            "kecamatan": _nama_tingkat(con, kec), "kabupaten_kota": _nama_tingkat(con, kab),
            "provinsi": _nama_tingkat(con, prov), "kode_kecamatan": kec, "kode_kabupaten_kota": kab,
            "titik_acuan": {"lat": lat, "lon": lon, "sumber": ts} if ada else None,
            "titik_status": "ada" if ada else "belum_tersedia"}


def cari_desa(con: sqlite3.Connection, q: str, kode_kab: str | None = None, batas: int = 10,
              tingkat: tuple[str, ...] = ("desa", "kecamatan")) -> dict:
    """Pencarian nama. Gagal-tertutup: tabel belum dimuat -> tidak_tersedia, bukan hasil kosong."""
    try:
        total = con.execute("SELECT COUNT(*) FROM gazetir").fetchone()[0]
    except sqlite3.OperationalError:
        total = 0
    dasar = {"sumber": SUMBER, "turunan": True, "label": LABEL}
    if total == 0:
        return {**dasar, "status": "tidak_tersedia", "hasil": [],
                "alasan": "gazetir belum dimuat; hasil kosong di sini tidak berarti desa itu tidak ada"}
    kunci = norm_cari(q)
    if len(kunci) < 2:
        return {**dasar, "status": "kueri_terlalu_pendek", "hasil": []}
    ph = ",".join("?" * len(tingkat))
    sql = (f"SELECT kode, nama, tingkat, kode_kec, kode_kab, kode_prov, lat, lon, titik_sumber, nama_norm "
           f"FROM gazetir WHERE tingkat IN ({ph})")
    par: list = list(tingkat)
    if kode_kab:
        sql += " AND kode_kab = ?"
        par.append(kode_kab)
    kandidat = con.execute(sql, par).fetchall()
    persis, awalan, isi = [], [], []
    for r in kandidat:
        n = " ".join(w for w in r[9].split() if w not in _KATA_UMUM) or r[9]
        if n == kunci:
            persis.append(r[:9])
        elif n.startswith(kunci):
            awalan.append(r[:9])
        elif kunci in n:
            isi.append(r[:9])
    hasil = [_bentuk(con, r, "persis") for r in persis] + [_bentuk(con, r, "awalan") for r in awalan] \
        + [_bentuk(con, r, "mengandung") for r in isi]
    if not hasil:  # salah ketik hanya dicoba kalau tidak ada kecocokan sama sekali
        peta = {}
        for r in kandidat:
            peta.setdefault(" ".join(w for w in r[9].split() if w not in _KATA_UMUM) or r[9], []).append(r[:9])
        ada = {h["kode"] for h in hasil}
        for n in difflib.get_close_matches(kunci, list(peta), n=5, cutoff=0.75):
            for r in peta[n]:
                if r[0] not in ada:
                    hasil.append(_bentuk(con, r, "mirip_ejaan"))
    # ambiguitas: nama desa yang sama di banyak kecamatan/kabupaten tetap ditampilkan semua
    return {**dasar, "status": "ada" if hasil else "tidak_ditemukan", "hasil": hasil[:batas],
            "jumlah_total": len(hasil),
            "catatan": "Nama desa dapat sama di banyak kecamatan; pilih yang kecamatan dan kabupatennya sesuai. "
                       "Titik acuan desa belum tersedia kecuali tertulis ada."}


def titik_desa(con: sqlite3.Connection, kode: str) -> dict:
    """Koordinat acuan satu desa atau 'belum_tersedia'. Tidak pernah menebak."""
    r = con.execute("SELECT lat, lon, titik_sumber FROM gazetir WHERE kode=?", (kode,)).fetchone()
    if r is None:
        return {"status": "kode_tidak_dikenal"}
    if r[0] is None:
        return {"status": "belum_tersedia",
                "alasan": "belum ada sumber titik acuan desa yang berlisensi jelas"}
    return {"status": "ada", "lat": r[0], "lon": r[1], "sumber": r[2]}


def muat_titik_osm(con: sqlite3.Connection, elemen: list[dict], kode_kab: str) -> int:
    """Pasangkan titik OSM (`place=village|hamlet|suburb|neighbourhood`) ke desa dalam satu kabupaten/kota.
    Urutan: (1) tag `ref` berisi kode wilayah yang ada di gazetir pada kabupaten/kota ini DAN namanya cukup mirip
    (pengaman terhadap `ref` yang salah); (2) nama persis yang unik di dalam kabupaten/kota. Nama ganda dan
    kode yang bentrok dilewati, bukan ditebak. Mengembalikan jumlah desa yang mendapat titik."""
    desa: dict[str, list[str]] = {}
    nama_kode: dict[str, str] = {}
    for kode, nama_norm in con.execute("SELECT kode, nama_norm FROM gazetir WHERE tingkat='desa' AND kode_kab=?", (kode_kab,)):
        desa.setdefault(nama_norm, []).append(kode)
        nama_kode[kode] = nama_norm
    sudah: dict[str, tuple] = {}      # kode -> (lat, lon); satu desa hanya boleh dapat satu titik
    bentrok: set[str] = set()
    for e in elemen:
        t = e.get("tags", {})
        if t.get("place") not in {"village", "hamlet", "suburb", "neighbourhood"} or "name" not in t:
            continue
        lat, lon = e.get("lat"), e.get("lon")
        if lat is None or lon is None:
            continue
        nama = norm(t["name"])
        kode = None
        ref = (t.get("ref") or "").strip()
        if ref in nama_kode and difflib.SequenceMatcher(None, nama, nama_kode[ref]).ratio() >= 0.8:
            kode = ref
        elif len(desa.get(nama, [])) == 1:
            kode = desa[nama][0]
        if kode is None:
            continue
        if kode in sudah and sudah[kode] != (lat, lon):
            bentrok.add(kode)
        sudah.setdefault(kode, (lat, lon))
    n = 0
    for kode, (lat, lon) in sudah.items():
        if kode in bentrok:
            continue
        con.execute("UPDATE gazetir SET lat=?, lon=?, titik_sumber=? WHERE kode=?",
                    (lat, lon, "© kontributor OpenStreetMap (ODbL)", kode))
        n += 1
    con.commit()
    return n


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    con = sqlite3.connect(DB_PATH)
    if cmd == "muat":
        print(muat(con, SQL_PATH.read_text(encoding="utf-8")))
    elif cmd == "titik" and len(sys.argv) > 3:      # python -m lensa.gazetir titik garut 32.05
        import json as _j
        d = _j.loads(Path(f"data/osm/raw_{sys.argv[2]}.json").read_text(encoding="utf-8"))
        print("desa bertitik:", muat_titik_osm(con, d["elements"], sys.argv[3]))
    elif cmd == "cari" and len(sys.argv) > 2:
        import json
        print(json.dumps(cari_desa(con, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None),
                         ensure_ascii=False, indent=1)[:3000])
    else:
        print(__doc__)
