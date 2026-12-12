"""Isi feed rekomendasi (panduan v3.5, P3): `terkini.json` per gunung dan `perubahan-rekomendasi.atom`.

B menyerahkan ISI (dict dan string XML); endpoint ada di A, halaman dokumentasi di D1.
Feed adalah catatan perubahan dokumen yang DITARIK sistem lain (mis. sistem booking pendakian),
bukan notifikasi yang dikirim ke HP.

Aturan:
- Teks PVMBG VERBATIM; ringkasan perubahan buatan Lensa memakai kata netral dan berlabel turunan.
- Setiap entri membawa sumber, waktu terbit (`diterbitkan`), waktu ambil (`diambil`), `kedaluwarsa`,
  `turunan`, dan disclaimer "bukan kanal peringatan resmi PVMBG".
- Gagal-tertutup: rekomendasi yang diambil lebih lama dari `maks_umur_s` tidak dikirim sebagai teks
  terkini (kecuali `mode_beku=True`, yang diberi label "Data per …"). Riwayat perubahan yang sudah
  terbit tetap dimuat di Atom karena berupa catatan historis dengan tanggal terbitnya.
- `versi_unik` adalah daftar versi urut waktu: dari lembar.muat_versi_unik() (tabel B) atau dibangun A
  dari var_report. Tiap elemen: urutan, teks_verbatim, pertama_tanggal, terakhir_tanggal, jumlah_laporan,
  berganti_ganti, celah_arsip_sebelum, share_url.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from gunungapi.ekstraksi_rekomendasi import ekstrak
from gunungapi.rekomendasi_versi import perubahan_entitas

SUMBER = "MAGMA Indonesia, PVMBG"
DISCLAIMER = "Aplikasi ini bukan kanal peringatan resmi PVMBG."
TURUNAN = "Informasi turunan Lensa, bukan informasi resmi PVMBG"
MAKS_UMUR_S = 15 * 60
MAKS_ENTRI = 50
NS = "http://www.w3.org/2005/Atom"


def _waktu(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _field(teks: str) -> list[dict]:
    return [{"nilai_km": j["nilai_km"], "teks_asli": j["teks_asli"], "bentuk": j["bentuk"],
             "makna": j["makna"], "sektor": j["sektor"], "sungai": j["sungai"], "batas": j["batas"]}
            for j in ekstrak(teks)["jarak_km"] if j["yakin"]]


def _sasaran(teks: str) -> list[str]:
    return ekstrak(teks)["sasaran"]


def ringkas_perubahan(lama: str | None, baru: str) -> dict:
    """Perubahan jarak, arah, sungai antar dua versi, dalam bentuk data dan satu kalimat netral."""
    if lama is None:
        return {"ada_versi_sebelumnya": False, "ringkasan": "Versi pertama yang tercatat di arsip Lensa.",
                "entitas": None}
    e = perubahan_entitas(lama, baru)
    bagian = []
    for kunci, nama in (("jarak", "jarak"), ("arah", "arah sektor"), ("sungai", "sungai")):
        if e[kunci]["dihapus"]:
            bagian.append(f"{nama} dihapus: {', '.join(e[kunci]['dihapus'])}")
        if e[kunci]["ditambah"]:
            bagian.append(f"{nama} ditambah: {', '.join(e[kunci]['ditambah'])}")
    ringkasan = ("Perubahan pada " + "; ".join(bagian) + "." if bagian
                 else "Tidak ada perubahan pada jarak, arah sektor, atau sungai; "
                      "teks berubah pada bagian lain. Baca teks lengkap di bawah.")
    return {"ada_versi_sebelumnya": True, "ringkasan": ringkasan, "entitas": e}


def daftar_perubahan(code: str, versi_unik: list[dict], nama_gunung: str | None = None,
                     maks: int = MAKS_ENTRI) -> list[dict]:
    """Satu elemen per versi unik (terbaru dulu), dengan ringkasan perubahan dari versi sebelumnya."""
    out = []
    for i, v in enumerate(versi_unik):
        lama = versi_unik[i - 1]["teks_verbatim"] if i > 0 else None
        out.append({"code": code, "nama_gunung": nama_gunung, "versi": v["urutan"],
                    "terbit": v["pertama_tanggal"], "terakhir_dilihat": v["terakhir_tanggal"],
                    "jumlah_laporan": v["jumlah_laporan"], "share_url": v.get("share_url"),
                    "berganti_ganti": bool(v.get("berganti_ganti")),
                    "celah_arsip_sebelum": bool(v.get("celah_arsip_sebelum")),
                    "teks_verbatim": v["teks_verbatim"],
                    "perubahan": ringkas_perubahan(lama, v["teks_verbatim"])})
    out.sort(key=lambda x: (x["terbit"], x["versi"]), reverse=True)
    return out[:maks]


def terkini_json(code: str, versi_unik: list[dict], *, nama_gunung: str | None = None,
                 diambil: str | None = None, sekarang: datetime | None = None,
                 maks_umur_s: float = MAKS_UMUR_S, mode_beku: bool = False) -> dict:
    """Isi /api/rekomendasi/{code}/terkini.json."""
    sekarang = sekarang or datetime.now(timezone.utc)
    dasar = {"code": code, "nama_gunung": nama_gunung, "sumber": SUMBER,
             "diambil": diambil, "turunan": True, "catatan_turunan": TURUNAN, "disclaimer": DISCLAIMER}
    if not versi_unik:
        return {**dasar, "status": "belum_tersedia", "tampil": False, "kedaluwarsa": None,
                "diterbitkan": None, "alasan": "Riwayat rekomendasi belum tersedia — lihat MAGMA."}
    v = versi_unik[-1]
    sebelumnya = versi_unik[-2]["teks_verbatim"] if len(versi_unik) > 1 else None
    t_ambil = _waktu(diambil)
    umur = None if t_ambil is None else max(0.0, (sekarang - t_ambil).total_seconds())
    kedaluwarsa = umur is None or umur > maks_umur_s
    dasar.update(diterbitkan=v["terakhir_tanggal"], kedaluwarsa=kedaluwarsa,
                 umur_s=None if umur is None else round(umur), jumlah_versi=len(versi_unik),
                 share_url=v.get("share_url"))
    if kedaluwarsa and not mode_beku:
        return {**dasar, "status": "tidak_dapat_diverifikasi", "tampil": False,
                "alasan": "Rekomendasi terkini tidak dapat diverifikasi — lihat MAGMA."}
    isi = {**dasar, "status": "ada", "tampil": True,
           "versi_terkini": {"urutan": v["urutan"], "berlaku_sejak": v["pertama_tanggal"],
                             "terakhir_dilihat": v["terakhir_tanggal"], "jumlah_laporan": v["jumlah_laporan"],
                             "teks_verbatim": v["teks_verbatim"], "field": _field(v["teks_verbatim"]),
                             "sasaran": _sasaran(v["teks_verbatim"])},
           "perubahan_dari_versi_sebelumnya": ringkas_perubahan(sebelumnya, v["teks_verbatim"])}
    if kedaluwarsa and mode_beku:
        isi["label_data"] = f"Data per {diambil}; akses API kompetisi telah berakhir"
    return isi


def atom_perubahan(sumber: dict[str, tuple[str | None, list[dict]]], *, base_url: str = "",
                   sekarang: datetime | None = None, maks: int = MAKS_ENTRI,
                   judul: str = "Perubahan rekomendasi gunung api (turunan Lensa dari MAGMA Indonesia)") -> str:
    """Atom 1.0. `sumber` = {code: (nama_gunung, versi_unik)}."""
    sekarang = sekarang or datetime.now(timezone.utc)
    semua = []
    for code, (nama, versi) in sumber.items():
        semua.extend(daftar_perubahan(code, versi, nama))
    semua.sort(key=lambda x: (x["terbit"], x["code"], x["versi"]), reverse=True)
    semua = semua[:maks]
    ET.register_namespace("", NS)
    feed = ET.Element(f"{{{NS}}}feed")

    def tambah(induk, tag, teks=None, **attr):
        e = ET.SubElement(induk, f"{{{NS}}}{tag}", attr)
        if teks is not None:
            e.text = teks
        return e

    tambah(feed, "id", "urn:lensa:feed:perubahan-rekomendasi")
    tambah(feed, "title", judul)
    tambah(feed, "subtitle", f"{TURUNAN}. {DISCLAIMER} Sumber: {SUMBER}.")
    tambah(feed, "updated", sekarang.strftime("%Y-%m-%dT%H:%M:%SZ"))
    tambah(feed, "link", rel="self", href=f"{base_url}/feed/perubahan-rekomendasi.atom")
    pengarang = tambah(feed, "author")
    tambah(pengarang, "name", "Lensa MAGMA (turunan dari data MAGMA Indonesia, PVMBG)")
    for p in semua:
        nama = p["nama_gunung"] or p["code"]
        e = tambah(feed, "entry")
        tambah(e, "id", f"urn:lensa:rekomendasi:{p['code']}:v{p['versi']}")
        tambah(e, "title", f"Rekomendasi {nama}: versi {p['versi']} tercatat {p['terbit']}")
        tambah(e, "updated", f"{p['terbit']}T00:00:00Z")
        if p["share_url"]:
            tambah(e, "link", rel="alternate", href=p["share_url"])
        tambah(e, "link", rel="related", href=f"{base_url}/api/rekomendasi/{p['code']}/terkini.json")
        tambah(e, "category", term=p["code"], label=nama)
        catatan = []
        if p["berganti_ganti"]:
            catatan.append("Catatan: teks ini pernah berganti-ganti dengan versi lain di arsip.")
        if p["celah_arsip_sebelum"]:
            catatan.append("Catatan: arsip Lensa berlubang sebelum versi ini; mungkin berlaku lebih awal.")
        isi = "\n".join([
            f"{p['perubahan']['ringkasan']} ({TURUNAN}.)",
            "", "Teks PVMBG (apa adanya):", " ".join(p["teks_verbatim"].split()), "",
            *catatan, f"Terakhir dilihat di laporan: {p['terakhir_dilihat']} ({p['jumlah_laporan']} laporan).",
            f"Sumber: {SUMBER}. {DISCLAIMER} Cek MAGMA untuk informasi terkini."])
        tambah(e, "content", isi, type="text")
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(feed, encoding="unicode")


def muat_semua_dari_sqlite(con: sqlite3.Connection) -> dict[str, tuple[str | None, list[dict]]]:
    """Sumber B: tabel rekomendasi_versi_unik; nama gunung dari tabel gunung_kartu bila ada."""
    from lensa.lembar import muat_versi_unik
    nama = {}
    try:
        nama = dict(con.execute("SELECT code, nama FROM gunung_kartu"))
    except sqlite3.DatabaseError:
        pass
    kode = [r[0] for r in con.execute("SELECT DISTINCT code FROM rekomendasi_versi_unik ORDER BY code")]
    return {c: (nama.get(c), muat_versi_unik(con, c)) for c in kode}
