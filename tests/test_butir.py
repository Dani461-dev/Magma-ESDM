"""Uji butir rekomendasi dan kategori tindakan bantu (P4). Tanpa jaringan."""
import json
import re
import sqlite3

import pytest

from gerakantanah import butir as b
from lensa.forbidden_words import FORBIDDEN


def test_pecah_butir_satu_per_baris_buang_nomor_dan_judul():
    t = "Rekomendasi\n1. Masyarakat agar meningkatkan kewaspadaan saat hujan;\n2) Menanam pohon berakar dalam.\n"
    r = b.pecah_butir(t)
    assert [x["teks"] for x in r] == ["Masyarakat agar meningkatkan kewaspadaan saat hujan",
                                      "Menanam pohon berakar dalam."]


def test_baris_lanjutan_huruf_kecil_digabung():
    r = b.pecah_butir("Membuat saluran kedap air\nyang diarahkan ke sungai utama.\nMenanam pohon berakar dalam.")
    assert len(r) == 2 and "yang diarahkan ke sungai utama" in r[0]["teks"]


def test_baris_berakhir_titik_dua_adalah_pengantar():
    r = b.pecah_butir("Rekomendasi khusus untuk lokasi 1:\nMenanam pohon berakar dalam.")
    assert r[0]["pengantar"] is True and r[1]["pengantar"] is False
    r = b.pecah_butir("Mengingat curah hujan masih tinggi untuk menghindari korban jiwa disarankan:")
    assert r[0]["pengantar"] is True


@pytest.mark.parametrize("teks,harus", [
    ("Masyarakat agar meningkatkan kewaspadaan terutama pada saat hujan", {"pemantauan_hujan"}),
    ("1 (satu) rumah yang rusak direlokasi ke tempat yang lebih aman", {"relokasi"}),
    ("Meningkatkan sosialisasi kepada masyarakat untuk lebih mengenal gerakan tanah", {"sosialisasi_rambu"}),
    ("Tidak mengembangkan permukiman yang mendekat ke arah tebing", {"larangan_membangun"}),
    ("Menanami lereng dengan tanaman berakar kuat dan dalam", {"vegetasi"}),
    ("Dilakukan penyelidikan gerakan tanah secara rinci jika akan melakukan penyayatan lereng", {"kajian_lanjutan"}),
])
def test_aturan_dasar(teks, harus):
    assert harus <= set(b.kategori_butir(teks))


def test_kata_relokasi_sebagai_kata_benda_bukan_tindakan_relokasi():
    k = b.kategori_butir("Karakteristik geologi di lahan relokasi mencirikan daya dukung tanah yang cukup tinggi")
    assert "relokasi" not in k and "kelayakan_lahan" in k


def test_keterangan_gambar_dan_pernyataan_wewenang_bukan_tindakan():
    assert b.kategori_butir("Gambar 3. Peta Geologi Calon Lahan Relokasi di Kecamatan X") == []
    assert b.kategori_butir("PVMBG hanya menyampaikan potret potensi bencana geologi dan tidak berhak melarang "
                            "pembangunan pada lahan relokasi") == []


def test_kewaspadaan_tanpa_hujan_atau_perkembangan_bukan_pemantauan():
    assert "pemantauan_hujan" not in b.kategori_butir("Pemasangan rambu untuk meningkatkan kewaspadaan")


def test_satu_butir_bisa_banyak_kategori():
    k = set(b.kategori_butir("Lahan terbuka agar ditanami rerumputan dan dibuat saluran drainase kedap air"))
    assert {"vegetasi", "drainase_air"} <= k


def test_nama_wilayah_persis_tidak_ikut_menangkap_nama_lain():
    assert b._nama_wilayah("Kabupaten Bandung") == ["BANDUNG", "KABUPATEN BANDUNG", "KOTA BANDUNG"]
    assert "KABUPATEN BANDUNG BARAT" not in b._nama_wilayah("Bandung")


@pytest.fixture()
def con():
    c = sqlite3.connect(":memory:")
    b.siapkan(c)
    rows = [("a1", "k1", 1, "x", 0, ["drainase_air", "vegetasi"], "KABUPATEN GARUT"),
            ("a2", "k1", 2, "x", 0, [], "KABUPATEN GARUT"),
            ("a3", "k1", 3, "x", 1, [], "KABUPATEN GARUT"),            # pengantar: tidak dihitung
            ("b1", "k2", 1, "x", 0, ["drainase_air"], "KABUPATEN BANDUNG"),
            ("c1", "k3", 1, "x", 0, ["relokasi"], "KABUPATEN BANDUNG BARAT")]
    c.executemany("INSERT INTO rekomendasi_butir VALUES (?,?,?,?,?,?,?,NULL,1)",
                  [(i, k, n, t, p, json.dumps(ks), kab) for i, k, n, t, p, ks, kab in rows])
    return c


def test_jenis_terbanyak_hitungan_dan_pengantar_tidak_dihitung(con):
    r = b.jenis_terbanyak(con, "Garut")
    assert r["status"] == "ada" and r["jumlah_butir"] == 2 and r["jumlah_kajian"] == 1
    d = {k["kategori"]: k for k in r["kategori"]}
    assert d["drainase_air"]["butir"] == 1 and d["drainase_air"]["dari_butir"] == 2
    assert d["tidak_terkategori"]["butir"] == 1
    assert "persen" not in json.dumps(r).lower() or "bukan persen" in json.dumps(r).lower()


def test_bandung_tidak_menyertakan_bandung_barat_dan_pembanding_gabungan(con):
    r = b.jenis_terbanyak(con, "Bandung", bandingkan_lainnya=True)
    assert r["jumlah_butir"] == 1
    assert r["pembanding"]["jumlah_butir"] == 3          # Garut (2, tanpa pengantar) + Bandung Barat (1)
    assert "relokasi" in {k["kategori"] for k in r["pembanding"]["kategori"]}


def test_gagal_tertutup_tabel_belum_ada_dan_wilayah_tanpa_butir(con):
    assert b.jenis_terbanyak(sqlite3.connect(":memory:"), "Garut")["status"] == "tidak_tersedia"
    r = b.jenis_terbanyak(con, "Wilayah Antah Berantah")
    assert r["status"] == "tidak_ada_butir" and "bukan berarti tidak ada kajian" in r["alasan"]


def test_label_dan_catatan_tanpa_kata_terlarang_dan_berlabel_turunan(con):
    r = b.jenis_terbanyak(con, "Garut")
    assert r["turunan"] is True and "bukan klasifikasi resmi PVMBG" in r["label"]
    for t in (b.LABEL, b.CATATAN, *b.KATEGORI.values()):
        for w in FORBIDDEN:
            assert not re.search(rf"\b{re.escape(w)}\b", t, re.I), f"'{w}' di: {t}"
