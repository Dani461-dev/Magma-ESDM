"""Riwayat perubahan teks rekomendasi gunung api (Q4).

- Teks rekomendasi diambil verbatim dari laporan VAR.
- Normalisasi HANYA untuk membandingkan (spasi, baris baru, huruf besar/kecil);
  yang disimpan dan ditampilkan tetap teks asli.
- Versi baru dicatat setiap kali teks (ternormalisasi) berbeda dari laporan sebelumnya
  dalam urutan waktu. Kalau teks kembali ke versi lama, versi itu dicatat lagi
  dengan `sama_dengan_versi` menunjuk versi pertama yang identik.
- Diff kata per kata dengan difflib + ekstraksi entitas penting: jarak (km/meter),
  sektor/arah, dan nama sungai.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import sqlite3
from datetime import date

from gunungapi.var_db import iter_var, jenis_laporan
from lensa.gateway import DB_PATH

ARAH = r"(?:barat\s*daya|barat\s*laut|timur\s*laut|tenggara|selatan|utara|barat|timur)"
_SEP_ARAH = r"\s*(?:-|–|—|/|,|\bdan\b|\bhingga\b|\bsampai\b|\bserta\b)\s*"
RE_JARAK = re.compile(r"(\d+(?:[.,]\d+)?)\s*(km|kilometer|meter|m)\b", re.I)
# arah mata angin setelah "sektor", "sektoral", "bagian", atau "arah"; boleh gabungan
# ("sektor lereng selatan-tenggara", "sektor timur dan timurlaut", "bagian, selatan dan tenggara")
RE_FRASA_ARAH = re.compile(
    rf"\b(?:sektor(?:al)?|bagian|arah)\s*,?\s+(?:lereng\s+)?({ARAH}(?:{_SEP_ARAH}{ARAH})*)", re.I)
RE_ARAH_KATA = re.compile(ARAH, re.I)
_NAMA = r"(?!Dan\b)[A-Z][a-z]+"  # "Dan" kapital adalah kata sambung, bukan nama (temuan uji R08)
RE_BESUK = re.compile(rf"\bBesuk\s+{_NAMA}")
# "Sungai Boyong", "sungai Gendol, Kuning, ... Dan Putih", "Kali Gendol"
RE_SUNGAI = re.compile(
    rf"\b(?:[Ss]ungai|[Kk]ali)\s+({_NAMA}(?:\s*,\s*{_NAMA})*(?:\s*,?\s*(?:dan|Dan)\s+{_NAMA})?)")
_BUKAN_NAMA = {"Besuk"}  # "Kali Besuk X" ditangani RE_BESUK


def normalisasi(teks: str) -> str:
    t = re.sub(r"\s+", " ", teks or "").strip().lower()
    t = re.sub(r"^rekomendasi\s*:?\s*", "", t)
    return t


def _jarak(nilai: str, satuan: str) -> str:
    v = float(nilai.replace(",", "."))
    s = "km" if satuan.lower() in ("km", "kilometer") else "meter"
    return f"{v:g} {s}"


def _arah(kata: str) -> str:
    k = re.sub(r"\s+", "", kata.lower())
    for gab in ("barat daya", "barat laut", "timur laut"):
        k = k.replace(gab.replace(" ", ""), gab)
    return k


def entitas(teks: str) -> dict[str, list[str]]:
    """Ekstrak jarak (km/meter), arah sektor, dan nama sungai. Bentuk keluaran:
    jarak '13 km' / '500 meter'; arah 'tenggara' / 'barat daya'; sungai 'Boyong' / 'Besuk Kobokan'."""
    t = re.sub(r"\s+", " ", teks or "")
    jarak = {_jarak(a, u) for a, u in RE_JARAK.findall(t)}
    arah = {_arah(w) for m in RE_FRASA_ARAH.finditer(t) for w in RE_ARAH_KATA.findall(m.group(1))}
    sungai = set(RE_BESUK.findall(t))
    for m in RE_SUNGAI.finditer(t):
        for nama in re.split(r"\s*,\s*|\s*,?\s*\b(?:dan|Dan)\s+", m.group(1)):
            if nama and nama not in _BUKAN_NAMA:
                sungai.add(nama)
    return {"jarak": sorted(jarak), "arah": sorted(arah), "sungai": sorted(sungai)}


def diff_kata(lama: str, baru: str) -> list[dict]:
    """Daftar potongan: {'op': 'sama'|'hapus'|'tambah', 'teks': ...} untuk tampilan berdampingan."""
    # Diff per kata; perbedaan spasi/baris baru diabaikan.
    a, b = re.findall(r"\S+", lama or ""), re.findall(r"\S+", baru or "")
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op == "equal":
            out.append({"op": "sama", "teks": " ".join(a[i1:i2])})
        else:
            if i2 > i1:
                out.append({"op": "hapus", "teks": " ".join(a[i1:i2])})
            if j2 > j1:
                out.append({"op": "tambah", "teks": " ".join(b[j1:j2])})
    return out


def perubahan_entitas(lama: str, baru: str) -> dict:
    ea, eb = entitas(lama), entitas(baru)
    return {k: {"dihapus": sorted(set(ea[k]) - set(eb[k])),
                "ditambah": sorted(set(eb[k]) - set(ea[k]))} for k in ea}


def bangun_versi(code: str, con: sqlite3.Connection | None = None) -> list[dict]:
    laporan = sorted(iter_var(con, code), key=lambda it: it["laporan_terakhir"]["noticenumber"])
    versi: list[dict] = []
    first_hash: dict[str, int] = {}
    for it in laporan:
        lap = it["laporan_terakhir"]
        teks = lap.get("rekomendasi") or ""
        if not teks.strip():
            continue
        h = hashlib.sha256(normalisasi(teks).encode()).hexdigest()[:16]
        if versi and versi[-1]["hash"] == h:
            v = versi[-1]
            v["terakhir_noticenumber"] = lap["noticenumber"]
            v["terakhir_tanggal"] = lap["tanggal"]
            v["jumlah_laporan"] += 1
            v["jenis_laporan"][jenis_laporan(it)] = v["jenis_laporan"].get(jenis_laporan(it), 0) + 1
            continue
        prev = versi[-1] if versi else None
        celah = bool(prev) and (
            date.fromisoformat(lap["tanggal"]) - date.fromisoformat(prev["terakhir_tanggal"])).days > 2
        v = {
            "celah_arsip_sebelum": celah,
            "code": code,
            "versi_ke": len(versi) + 1,
            "hash": h,
            "sama_dengan_versi": first_hash.get(h),
            "teks_verbatim": teks,
            "mulai_noticenumber": lap["noticenumber"],
            "mulai_tanggal": lap["tanggal"],
            "terakhir_noticenumber": lap["noticenumber"],
            "terakhir_tanggal": lap["tanggal"],
            "jumlah_laporan": 1,
            "jenis_laporan": {jenis_laporan(it): 1},
            "status_di_laporan": it["gunung_api"].get("status"),
            "share_url": (it.get("share") or {}).get("url"),
            "fetched_at": it["_fetched_at"],
            "diff_dari_sebelumnya": diff_kata(prev["teks_verbatim"], teks) if prev else None,
            "perubahan_entitas": perubahan_entitas(prev["teks_verbatim"], teks) if prev else None,
            "entitas": entitas(teks),
        }
        first_hash.setdefault(h, v["versi_ke"])
        versi.append(v)
    return versi


def versi_unik(versi: list[dict]) -> list[dict]:
    """Satu entri per teks berbeda, urut menurut kemunculan pertama. Untuk tampilan riwayat:
    perubahan 'bolak-balik' antara teks yang sama tidak membuat entri baru, tetapi ditandai."""
    by: dict[str, dict] = {}
    for v in versi:
        u = by.get(v["hash"])
        if u is None:
            by[v["hash"]] = u = {
                "code": v["code"], "hash": v["hash"], "teks_verbatim": v["teks_verbatim"],
                "pertama_tanggal": v["mulai_tanggal"], "pertama_noticenumber": v["mulai_noticenumber"],
                "terakhir_tanggal": v["terakhir_tanggal"], "jumlah_laporan": 0, "jumlah_segmen": 0,
                "status_di_laporan": set(), "celah_arsip_sebelum": v["celah_arsip_sebelum"],
                "share_url": v["share_url"], "entitas": v["entitas"]}
        u["terakhir_tanggal"] = max(u["terakhir_tanggal"], v["terakhir_tanggal"])
        u["jumlah_laporan"] += v["jumlah_laporan"]
        u["jumlah_segmen"] += 1
        u["status_di_laporan"].add(v["status_di_laporan"])
    out = sorted(by.values(), key=lambda u: u["pertama_noticenumber"])
    for i, u in enumerate(out):
        u["urutan"] = i + 1
        u["status_di_laporan"] = sorted(s for s in u["status_di_laporan"] if s is not None)
        u["berganti_ganti"] = u["jumlah_segmen"] > 1
        prev = out[i - 1] if i else None
        u["diff_dari_sebelumnya"] = diff_kata(prev["teks_verbatim"], u["teks_verbatim"]) if prev else None
        u["perubahan_entitas"] = perubahan_entitas(prev["teks_verbatim"], u["teks_verbatim"]) if prev else None
    return out


def simpan_unik(unik: list[dict], con: sqlite3.Connection) -> None:
    con.execute("""CREATE TABLE IF NOT EXISTS rekomendasi_versi_unik (
        code TEXT, urutan INTEGER, hash TEXT, teks_verbatim TEXT, pertama_tanggal TEXT,
        pertama_noticenumber TEXT, terakhir_tanggal TEXT, jumlah_laporan INTEGER,
        jumlah_segmen INTEGER, berganti_ganti INTEGER, status_di_laporan_json TEXT,
        celah_arsip_sebelum INTEGER, share_url TEXT, diff_json TEXT,
        perubahan_entitas_json TEXT, entitas_json TEXT,
        sumber TEXT DEFAULT 'MAGMA Indonesia, PVMBG', PRIMARY KEY (code, urutan))""")
    if unik:
        con.execute("DELETE FROM rekomendasi_versi_unik WHERE code=?", (unik[0]["code"],))
    for u in unik:
        con.execute("""INSERT INTO rekomendasi_versi_unik (code, urutan, hash, teks_verbatim,
            pertama_tanggal, pertama_noticenumber, terakhir_tanggal, jumlah_laporan, jumlah_segmen,
            berganti_ganti, status_di_laporan_json, celah_arsip_sebelum, share_url, diff_json,
            perubahan_entitas_json, entitas_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            u["code"], u["urutan"], u["hash"], u["teks_verbatim"], u["pertama_tanggal"],
            u["pertama_noticenumber"], u["terakhir_tanggal"], u["jumlah_laporan"], u["jumlah_segmen"],
            int(u["berganti_ganti"]), json.dumps(u["status_di_laporan"]), int(u["celah_arsip_sebelum"]),
            u["share_url"], json.dumps(u["diff_dari_sebelumnya"], ensure_ascii=False),
            json.dumps(u["perubahan_entitas"], ensure_ascii=False),
            json.dumps(u["entitas"], ensure_ascii=False)))
    con.commit()


def simpan(versi: list[dict], con: sqlite3.Connection) -> None:
    con.execute("""CREATE TABLE IF NOT EXISTS rekomendasi_versi (
        code TEXT, versi_ke INTEGER, hash TEXT, sama_dengan_versi INTEGER,
        teks_verbatim TEXT, mulai_noticenumber TEXT, mulai_tanggal TEXT,
        terakhir_noticenumber TEXT, terakhir_tanggal TEXT, jumlah_laporan INTEGER,
        jenis_laporan_json TEXT, status_di_laporan INTEGER, share_url TEXT, fetched_at TEXT,
        diff_json TEXT, perubahan_entitas_json TEXT, entitas_json TEXT,
        sumber TEXT DEFAULT 'MAGMA Indonesia, PVMBG',
        celah_arsip_sebelum INTEGER,
        PRIMARY KEY (code, versi_ke))""")
    if versi:
        con.execute("DELETE FROM rekomendasi_versi WHERE code=?", (versi[0]["code"],))
    for v in versi:
        con.execute("""INSERT INTO rekomendasi_versi (code, versi_ke, hash, sama_dengan_versi,
            teks_verbatim, mulai_noticenumber, mulai_tanggal, terakhir_noticenumber,
            terakhir_tanggal, jumlah_laporan, jenis_laporan_json, status_di_laporan, share_url,
            fetched_at, diff_json, perubahan_entitas_json, entitas_json, celah_arsip_sebelum)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            v["code"], v["versi_ke"], v["hash"], v["sama_dengan_versi"], v["teks_verbatim"],
            v["mulai_noticenumber"], v["mulai_tanggal"], v["terakhir_noticenumber"],
            v["terakhir_tanggal"], v["jumlah_laporan"], json.dumps(v["jenis_laporan"]),
            v["status_di_laporan"], v["share_url"], v["fetched_at"],
            json.dumps(v["diff_dari_sebelumnya"], ensure_ascii=False),
            json.dumps(v["perubahan_entitas"], ensure_ascii=False),
            json.dumps(v["entitas"], ensure_ascii=False), int(v["celah_arsip_sebelum"])))
    con.commit()


if __name__ == "__main__":
    import sys
    from gunungapi.jejak import KODE_JEJAK
    con = sqlite3.connect(DB_PATH)
    # tabel turunan: selalu dibangun ulang dari raw_response
    con.execute("DROP TABLE IF EXISTS rekomendasi_versi")
    con.execute("DROP TABLE IF EXISTS rekomendasi_versi_unik")
    for code in sys.argv[1:] or KODE_JEJAK:
        vs = bangun_versi(code, con)
        simpan(vs, con)
        un = versi_unik(vs)
        simpan_unik(un, con)
        print(f"{code}: {len(vs)} segmen versi, {len(un)} teks unik")
        for u in un:
            pe = u["perubahan_entitas"] or {}
            ringkas = {k: x for k, x in pe.items() if x["dihapus"] or x["ditambah"]}
            print(f"  #{u['urutan']} pertama {u['pertama_tanggal']} terakhir {u['terakhir_tanggal']} "
                  f"laporan={u['jumlah_laporan']} segmen={u['jumlah_segmen']} status={u['status_di_laporan']} "
                  f"celah={u['celah_arsip_sebelum']} {ringkas}")
