"""Uji ringkasan Jejak Rekomendasi (P5). Tanpa jaringan."""
import json
import re
import sqlite3

from gunungapi import jejak
from lensa.forbidden_words import FORBIDDEN


def _con(rows):
    c = sqlite3.connect(":memory:")
    c.execute("""CREATE TABLE rekomendasi_versi_unik (code TEXT, urutan INTEGER, pertama_tanggal TEXT,
        terakhir_tanggal TEXT, jumlah_laporan INTEGER, jumlah_segmen INTEGER, berganti_ganti INTEGER,
        celah_arsip_sebelum INTEGER, perubahan_entitas_json TEXT)""")
    c.execute("CREATE TABLE rekomendasi_versi (code TEXT, mulai_tanggal TEXT, celah_arsip_sebelum INTEGER)")
    for r in rows:
        if r[6]:
            c.execute("INSERT INTO rekomendasi_versi VALUES (?,?,1)", (r[0], r[2]))
    c.executemany("INSERT INTO rekomendasi_versi_unik VALUES (?,?,?,?,?,?,?,?,?)", rows)
    return c


def test_daftar_jejak_memuat_semeru_marapi_dan_gunung_level_iii():
    kode = jejak.KODE_JEJAK
    assert kode[0] == "SMR" and {"MAR", "MER", "AWU", "GUN", "PAP"} <= set(kode)
    assert 5 <= len(kode) - 1 <= 8      # Semeru + beberapa gunung lain


def test_ringkasan_satu_gunung_dengan_perubahan_terbaru():
    pe = json.dumps({"jarak_km": {"dihapus": ["20 km"], "ditambah": ["13 km"]}, "sungai": {"dihapus": [], "ditambah": []}})
    c = _con([("SMR", 1, "2025-12-01", "2025-12-10", 8, 2, 0, 0, None),
              ("SMR", 2, "2025-12-11", "2026-12-11", 40, 3, 1, 1, pe)])
    r = {x["code"]: x for x in jejak.ringkasan_jejak(c)}["SMR"]
    assert r["status"] == "ada" and r["jumlah_versi_unik"] == 2 and r["jumlah_laporan"] == 48
    assert r["arsip_tertua"] == "2025-12-01" and r["rekomendasi_terakhir_terlihat"] == "2026-12-11"
    assert r["arsip_menerus_sejak"] == "2025-12-11"      # celah terakhir: arsip menerus dimulai dari versi sesudah celah
    assert r["versi_terbaru_sejak"] == "2025-12-11"
    assert r["ada_berganti_ganti"] is True and r["ada_celah_arsip"] is True
    assert r["perubahan_versi_terbaru"] == {"jarak_km": {"dihapus": ["20 km"], "ditambah": ["13 km"]}}
    assert "tidak diketahui Lensa" in r["catatan"] and r["turunan"] is True


def test_celah_pada_versi_pertama_tidak_dihitung():
    c = _con([("SMR", 1, "2025-12-01", "2025-12-10", 8, 2, 0, 1, None)])
    assert {x["code"]: x for x in jejak.ringkasan_jejak(c)}["SMR"]["ada_celah_arsip"] is False


def test_gunung_tanpa_arsip_gagal_tertutup_bukan_entri_kosong():
    c = _con([("SMR", 1, "2025-12-01", "2025-12-10", 8, 2, 0, 0, None)])
    r = {x["code"]: x for x in jejak.ringkasan_jejak(c)}["MAR"]
    assert r["status"] == "belum_ada_arsip" and "alasan" in r
    assert "jumlah_versi_unik" not in r


def test_tabel_belum_ada_gagal_tertutup():
    rs = jejak.ringkasan_jejak(sqlite3.connect(":memory:"))
    assert len(rs) == len(jejak.JEJAK) and all(r["status"] == "belum_ada_arsip" for r in rs)


def test_teks_buatan_lensa_tanpa_kata_terlarang():
    for t in (jejak.CATATAN_ARSIP, jejak.LABEL):
        for w in FORBIDDEN:
            assert not re.search(rf"\b{re.escape(w)}\b", t, re.I), f"'{w}' di: {t}"
