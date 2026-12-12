"""Uji kasus mirip (P1) dan gazetir desa (P8). Tanpa jaringan dan tanpa model e5."""
import re
import sqlite3

import numpy as np
import pytest

from gerakantanah import kasus_mirip as km
from gerakantanah.kasus_mirip_eval import kappa
from lensa import gazetir as gz
from lensa.forbidden_words import FORBIDDEN

LONGSOR = ("Situasi Gerakan Tanah longsoran translasi pada lereng curam akibat hujan lebat selama dua hari, "
           "tanah lapukan tebal menutupi batupasir tufaan, material menimpa permukiman warga. " * 3)
BANJIR = ("Situasi Gerakan Tanah rayapan tanah pada lahan persawahan datar, retakan memanjang di jalan desa "
          "tanpa hujan deras, tanah lempung mengembang. " * 3)


def _korpus():
    def d(i, kab, kej):
        return {"id": i, "judul": f"Kajian {i}", "kabupaten": kab, "provinsi": "P", "relokasi": False,
                "kejadian": kej, "rekomendasi": "Rekomendasi teknis PVMBG untuk " + i + "." * 120, "url": "u" + i}
    return [d("a", "KAB GARUT", LONGSOR), d("b", "KAB GARUT", LONGSOR), d("c", "KAB CIANJUR", LONGSOR),
            d("d", "KAB BOGOR", BANJIR), d("e", "KAB SUMEDANG", LONGSOR + " tambahan")]


def test_bagian_kejadian_memotong_sebelum_rekomendasi():
    t = ("Pembuka lokasi. 3. Situasi Gerakan Tanah dan Dampak " + "longsor terjadi di lereng. " * 20 +
         "6. Rekomendasi Teknis jangan ikut " + "x " * 50)
    k = km.bagian_kejadian(t)
    assert k and k.startswith("3. Situasi") and "jangan ikut" not in k


def test_bagian_kejadian_none_untuk_laporan_tanpa_bagian_kejadian():
    assert km.bagian_kejadian("Laporan zonasi kerentanan. " * 40) is None
    assert km.bagian_kejadian(None) is None


def test_bm25_mengurutkan_teks_serupa_lebih_tinggi():
    b = km.BM25([LONGSOR, BANJIR])
    s = b.skor(LONGSOR)
    assert s[0] > s[1]


def test_peringkat_mengecualikan_kabupaten_yang_sama_dan_diri_sendiri():
    p = km.Pencari(_korpus())
    hasil = [j for j, _ in p.peringkat("a", "bm25", 3)]
    assert "a" not in hasil and "b" not in hasil          # b = kabupaten yang sama
    assert hasil[0] in {"c", "e"}                          # kejadian serupa dari kabupaten lain, bukan d


def test_e5_memakai_embedding_dan_gagal_keras_tanpa_embedding():
    korpus = _korpus()
    p = km.Pencari(korpus)
    with pytest.raises(RuntimeError):
        p.peringkat("a", "e5")
    emb = np.eye(len(korpus))
    emb[3] = emb[0] * 0.99 + emb[3] * 0.01
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)
    p = km.Pencari(korpus, emb)
    assert p.peringkat("a", "e5", 1)[0][0] == "d"


def test_kasus_mirip_gagal_tertutup_dan_berlabel():
    p = km.Pencari(_korpus())
    r = p.kasus_mirip("tidak-ada", "bm25")
    assert r["status"] == "tidak_tersedia" and r["turunan"] is True
    r = p.kasus_mirip("a", "bm25")
    assert r["status"] == "ada" and r["turunan"] and "bukan informasi resmi PVMBG" in r["label"]
    assert r["sumber"] == "MAGMA Indonesia, PVMBG" and len(r["kasus"]) == 3
    assert all(c["rekomendasi_pvmbg"].startswith("Rekomendasi teknis PVMBG") for c in r["kasus"])  # verbatim


def test_teks_buatan_lensa_tanpa_kata_terlarang():
    for t in (km.CATATAN, km.LABEL_TURUNAN, gz.LABEL):
        for w in FORBIDDEN:
            assert not re.search(rf"\b{re.escape(w)}\b", t, re.I), f"'{w}' di: {t}"


def test_kappa():
    assert kappa([1, 0, 1, 0], [1, 0, 1, 0]) == 1.0
    assert kappa([1, 1, 0, 0], [0, 0, 1, 1]) == -1.0
    assert abs(kappa([1, 1, 1, 0], [1, 1, 0, 0]) - 0.5) < 1e-9


# ------------------------------------------------------------------ gazetir
SQL = "/*\nnote     : Kode Wilayah contoh Kepmendagri No X Tahun 2025\n*/\nINSERT INTO t VALUES\n" + ",\n".join(
    [f"('32.05.03.{3000+i}','Isian {i}')" for i in range(1, 1100)] + [
        "('32','Jawa Barat')", "('32.05','Kabupaten Garut')", "('32.05.01','Garut Kota')",
        "('32.05.01.1001','Kota Kulon')", "('32.05.02','Karangpawitan')", "('32.05.02.2001','Margawati')",
        "('32.05.02.2002','Sukamulya')", "('32.04','Kabupaten Bandung')", "('32.04.01','Ciwidey')",
        "('32.04.01.2001','Margawati')", "('32.04.01.2002','D''Arta')"]) + ";"


@pytest.fixture()
def con():
    c = sqlite3.connect(":memory:")
    gz.muat(c, SQL)
    return c


def test_muat_menolak_berkas_rusak():
    c = sqlite3.connect(":memory:")
    with pytest.raises(ValueError):
        gz.muat(c, "bukan berkas wilayah")
    assert c.execute("select count(*) from sqlite_master where name='gazetir'").fetchone()[0] == 0


def test_tingkat_dan_hierarki(con):
    r = gz.cari_desa(con, "Kota Kulon")
    h = r["hasil"][0]
    assert (h["tingkat"], h["kecamatan"], h["kabupaten_kota"], h["provinsi"]) == (
        "desa", "Garut Kota", "Kabupaten Garut", "Jawa Barat")
    assert h["kode"] == "32.05.01.1001"


def test_nama_ganda_menampilkan_semua_dan_bisa_disaring_kabupaten(con):
    r = gz.cari_desa(con, "Margawati")
    assert {h["kabupaten_kota"] for h in r["hasil"] if h["tingkat"] == "desa"} == {"Kabupaten Garut", "Kabupaten Bandung"}
    r = gz.cari_desa(con, "Margawati", kode_kab="32.05")
    assert [h["kabupaten_kota"] for h in r["hasil"]] == ["Kabupaten Garut"]


def test_kata_umum_diabaikan_dan_apostrof(con):
    assert gz.cari_desa(con, "desa kota kulon")["hasil"][0]["nama"] == "Kota Kulon"
    assert gz.cari_desa(con, "D'Arta")["hasil"][0]["nama"] == "D'Arta"


def test_salah_ketik_hanya_jika_tidak_ada_kecocokan(con):
    r = gz.cari_desa(con, "Sukamulyaa")
    assert r["hasil"] and r["hasil"][0]["kecocokan"] == "mirip_ejaan"
    assert all(h["kecocokan"] != "mirip_ejaan" for h in gz.cari_desa(con, "Margawati")["hasil"])


def test_tidak_ditemukan_dan_kueri_pendek(con):
    assert gz.cari_desa(con, "qqqqzzzz")["status"] == "tidak_ditemukan"
    assert gz.cari_desa(con, "a")["status"] == "kueri_terlalu_pendek"


def test_gagal_tertutup_tabel_belum_dimuat():
    r = gz.cari_desa(sqlite3.connect(":memory:"), "Kota Kulon")
    assert r["status"] == "tidak_tersedia" and r["hasil"] == []
    assert "tidak berarti desa itu tidak ada" in r["alasan"]


def test_titik_acuan_tidak_pernah_ditebak(con):
    h = gz.cari_desa(con, "Kota Kulon")["hasil"][0]
    assert h["titik_acuan"] is None and h["titik_status"] == "belum_tersedia"
    assert gz.titik_desa(con, "32.05.01.1001")["status"] == "belum_tersedia"
    assert gz.titik_desa(con, "99.99")["status"] == "kode_tidak_dikenal"


def test_titik_osm_hanya_untuk_kecocokan_unik_dalam_kabupaten(con):
    el = [{"lat": -7.2, "lon": 107.9, "tags": {"place": "village", "name": "Kota Kulon"}},
          {"lat": -7.3, "lon": 107.8, "tags": {"place": "village", "name": "Sukamulya"}},
          {"lat": -7.4, "lon": 107.7, "tags": {"place": "hamlet", "name": "Tidak Ada"}},
          {"lat": -7.5, "lon": 107.6, "tags": {"amenity": "school", "name": "Kota Kulon"}}]
    assert gz.muat_titik_osm(con, el, "32.05") == 2
    t = gz.titik_desa(con, "32.05.01.1001")
    assert t["status"] == "ada" and "OpenStreetMap" in t["sumber"]
    # muat ulang gazetir tidak menghapus titik yang sudah dipasang
    gz.muat(con, SQL)
    assert gz.titik_desa(con, "32.05.01.1001")["status"] == "ada"


def test_titik_osm_lewat_kode_ref_dengan_pengaman_nama(con):
    el = [  # nama OSM ejaannya sedikit beda, tetapi ref benar -> terpasang
        {"lat": -7.21, "lon": 107.90, "tags": {"place": "village", "name": "Kota Kulon ", "ref": "32.05.01.1001"}},
        # ref menunjuk desa lain dengan nama jauh berbeda -> ditolak (jatuh ke pencocokan nama; tidak ada) 
        {"lat": -7.50, "lon": 107.50, "tags": {"place": "village", "name": "Cibodas Atas", "ref": "32.05.02.2002"}},
        # ref di kabupaten lain -> diabaikan
        {"lat": -7.60, "lon": 107.60, "tags": {"place": "village", "name": "Margawati", "ref": "32.04.01.2001"}},
    ]
    assert gz.muat_titik_osm(con, el, "32.05") == 2     # Kota Kulon (ref) + Margawati Garut (nama unik di 32.05)
    assert gz.titik_desa(con, "32.05.01.1001")["status"] == "ada"
    assert gz.titik_desa(con, "32.05.02.2002")["status"] == "belum_tersedia"    # Sukamulya tidak ikut tertebak
    assert gz.titik_desa(con, "32.05.02.2001")["status"] == "ada"
    assert gz.titik_desa(con, "32.04.01.2001")["status"] == "belum_tersedia"    # kabupaten lain tidak disentuh


def test_titik_osm_dua_titik_berbeda_untuk_satu_desa_dilewati(con):
    el = [{"lat": -7.2, "lon": 107.9, "tags": {"place": "village", "name": "Kota Kulon", "ref": "32.05.01.1001"}},
          {"lat": -7.9, "lon": 108.2, "tags": {"place": "hamlet", "name": "Kota Kulon", "ref": "32.05.01.1001"}}]
    gz.muat_titik_osm(con, el, "32.05")
    assert gz.titik_desa(con, "32.05.01.1001")["status"] == "belum_tersedia"
