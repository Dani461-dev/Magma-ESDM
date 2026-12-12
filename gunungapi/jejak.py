"""Jejak Rekomendasi untuk beberapa gunung api (panduan v3.5, P5).

Daftar gunung yang dibuatkan riwayat rekomendasinya, dan ringkasan per gunung untuk pemilih gunung di halaman
Jejak Rekomendasi. Isi riwayat (versi, diff per kata, perubahan jarak/arah/sungai) datang dari
`rekomendasi_versi.py`; modul ini hanya merangkum dan MENJAGA batas arsip: riwayat hanya mulai dari tanggal
arsip yang berhasil ditarik, dan versi sebelum itu tidak diketahui (bukan "tidak ada").

Daftar dipilih menurut panduan: Semeru (cerita utama), gunung berstatus Level III saat data ditarik (Merapi, Awu),
Marapi (kasus 2023), Lewotolok (Level II dengan laporan rutin), serta Guntur dan Papandayan.

    python -m gunungapi.jejak           # ringkasan semua gunung
"""
from __future__ import annotations

import json
import sqlite3
import sys

from lensa.gateway import DB_PATH

SUMBER = "MAGMA Indonesia, PVMBG"
LABEL = "Informasi turunan Lensa, bukan informasi resmi PVMBG"
CATATAN_ARSIP = ("Riwayat hanya mencakup laporan yang berhasil ditarik dari arsip MAGMA. Arsip yang menerus (tanpa "
                 "celah lebih dari dua hari) dimulai pada tanggal 'arsip_menerus_sejak'; laporan yang lebih lama hanya "
                 "titik-titik sampel. Rekomendasi di celah atau sebelum arsip tidak diketahui Lensa; itu bukan berarti "
                 "tidak ada. Periksa MAGMA untuk riwayat lengkap.")

JEJAK: list[tuple[str, str]] = [
    ("SMR", "Semeru"), ("MER", "Merapi"), ("MAR", "Marapi"), ("AWU", "Awu"),
    ("LEW", "Ili Lewotolok"), ("GUN", "Guntur"), ("PAP", "Papandayan"),
]
KODE_JEJAK = [c for c, _ in JEJAK]


def _ringkas_perubahan(pe_json: str | None) -> dict:
    """Hanya butir jarak/arah/sungai yang berubah, apa adanya dari ekstraksi entitas."""
    if not pe_json:
        return {}
    try:
        pe = json.loads(pe_json)
    except ValueError:
        return {}
    return {k: {"dihapus": v.get("dihapus", []), "ditambah": v.get("ditambah", [])}
            for k, v in (pe or {}).items() if v.get("dihapus") or v.get("ditambah")}


def ringkasan_jejak(con: sqlite3.Connection) -> list[dict]:
    """Satu entri per gunung dalam JEJAK. Gunung tanpa arsip menerima status `belum_ada_arsip`, bukan entri kosong."""
    hasil = []
    for code, nama in JEJAK:
        dasar = {"code": code, "nama": nama, "sumber": SUMBER, "turunan": True, "label": LABEL}
        try:
            rows = con.execute(
                "SELECT urutan, pertama_tanggal, terakhir_tanggal, jumlah_laporan, jumlah_segmen, berganti_ganti, "
                "celah_arsip_sebelum, perubahan_entitas_json FROM rekomendasi_versi_unik WHERE code=? ORDER BY urutan",
                (code,)).fetchall()
        except sqlite3.OperationalError:
            rows = []
        if not rows:
            hasil.append({**dasar, "status": "belum_ada_arsip",
                          "alasan": "arsip laporan gunung ini belum ditarik atau tidak memuat teks rekomendasi"})
            continue
        terakhir = rows[-1]
        try:
            celah = con.execute("SELECT MAX(mulai_tanggal) FROM rekomendasi_versi WHERE code=? AND "
                                "celah_arsip_sebelum=1", (code,)).fetchone()[0]
        except sqlite3.OperationalError:
            celah = None
        tertua = min(r[1] for r in rows)
        hasil.append({
            **dasar, "status": "ada",
            "arsip_tertua": tertua, "arsip_menerus_sejak": celah or tertua,
            "rekomendasi_terakhir_terlihat": max(r[2] for r in rows),
            "jumlah_versi_unik": len(rows), "jumlah_laporan": sum(r[3] for r in rows),
            "versi_terbaru_sejak": terakhir[1],
            "ada_berganti_ganti": any(r[5] for r in rows), "ada_celah_arsip": any(r[6] for r in rows[1:]),
            "perubahan_versi_terbaru": _ringkas_perubahan(terakhir[7]) if len(rows) > 1 else {},
            "catatan": CATATAN_ARSIP})
    return hasil


if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    for r in ringkasan_jejak(con):
        if r["status"] != "ada":
            print(f"{r['code']} {r['nama']}: {r['status']}")
            continue
        print(f"{r['code']} {r['nama']:14s} menerus sejak {r['arsip_menerus_sejak']} s.d. {r['rekomendasi_terakhir_terlihat']}  "
              f"{r['jumlah_laporan']:4d} laporan  {r['jumlah_versi_unik']:2d} versi unik  "
              f"berganti-ganti={r['ada_berganti_ganti']} celah={r['ada_celah_arsip']}")
