import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest

from gerakantanah.kajian import bangun_baris, bersihkan_html, koordinat, wilayah_dari_judul
from gerakantanah.lokasi import (haversine_km, kajian_sekitar, lapisan_prakiraan, sebaran_kabupaten,
                                 zona_resmi)

FIX = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("judul, kab, kec, prov", [
    ("Laporan Pemeriksaan Gerakan Tanah di Kecamatan Cilawu, Kabupaten Garut, Provinsi Jawa Barat",
     "KABUPATEN GARUT", "CILAWU", "JAWA BARAT"),
    ("Laporan Penyelidikan Gerakan Tanah Kec. Kertasari, Kab. Bandung, Provinsi Jawa Barat",
     "KABUPATEN BANDUNG", "KERTASARI", "JAWA BARAT"),
    ("Laporan Penyelidikan Gerakan Tanah di Kecamatan Wanayasa, Kab. Banjarnegara Provinsi Jawa Tengah",
     "KABUPATEN BANJARNEGARA", "WANAYASA", "JAWA TENGAH"),
    ("Tanggapan bencana gerakan tanah di Kabupaten Mojokerto, Jawa Timur",
     "KABUPATEN MOJOKERTO", None, "JAWA TIMUR"),
    ("Tanggapan Kejadian Gerakan Tanah Di Kota Balikpapan Provinsi Kalimantan Timur",
     "KOTA BALIKPAPAN", None, "KALIMANTAN TIMUR"),
    ("Laporan Penyelidikan Gerakan Tanah Kec. Cihara dan Kec. Bayah, Kab. Lebak, Provinsi Banten",
     "KABUPATEN LEBAK", "CIHARA", "BANTEN"),
    ("Kejadian di Tol, Kecamatan Ciambar. Kabupaten Sukabumi, Provinsi Jawa Barat",
     "KABUPATEN SUKABUMI", "CIAMBAR", "JAWA BARAT"),
    ("Laporan Penyelidikan Gerakan Tanah di Desa X, Kecamatan Y, Kabupaten Bandung Barat, Provinsi Jawa Barat",
     "KABUPATEN BANDUNG BARAT", "Y", "JAWA BARAT"),
])
def test_wilayah_dari_judul(judul, kab, kec, prov):
    w = wilayah_dari_judul(judul)
    assert (w["kabupaten_kota"], w["kecamatan"], w["provinsi"]) == (kab, kec, prov)


def test_judul_tanpa_kabupaten_tidak_ditebak():
    w = wilayah_dari_judul("Laporan Penyelidikan Gerakan Tanah Di Bitung, Sulawesi Utara")
    assert w["kabupaten_kota"] is None and w["provinsi"] == "SULAWESI UTARA"


@pytest.mark.parametrize("lat, lon, ok", [(0.0, 0.0, False), (5.21, 48.26, False), (None, None, False),
                                          (-7.4673, 107.8864, True)])
def test_koordinat_pengisi_dan_luar_indonesia_ditolak(lat, lon, ok):
    assert (koordinat(lat, lon)[0] is not None) is ok


def test_bersihkan_html():
    s = '<p class="x"><!-- [if !supportLists]--><strong>Kesimpulan&nbsp;dan</strong> Rekomendasi</p><p>1. A</p>'
    assert bersihkan_html(s) == "Kesimpulan dan Rekomendasi\n1. A"


def _item(**kw):
    base = {"id": "k1", "judul": "Laporan Pemeriksaan Lahan Relokasi di Kecamatan A, Kabupaten Garut, "
                                 "Provinsi Jawa Barat", "latitude": None, "longitude": None,
            "provinsi": None, "kabupaten_kota": None, "kecamatan": None, "kelurahan": None}
    return {**base, **kw}


def test_tanda_relokasi_dan_sumber_wilayah():
    r = bangun_baris(_item(), None, "t")
    assert r["lahan_relokasi"] == 1 and r["wilayah_sumber"] == "judul"
    r2 = bangun_baris(_item(judul="Laporan Gerakan Tanah di Kabupaten Garut", kabupaten_kota="KABUPATEN GARUT",
                            provinsi="JAWA BARAT"), None, "t")
    assert r2["lahan_relokasi"] == 0 and r2["wilayah_sumber"] == "api"


def test_haversine_satu_derajat_bujur_di_ekuator():
    assert haversine_km(0, 100, 0, 101) == pytest.approx(111.2, abs=0.1)


@pytest.fixture
def db():
    con = sqlite3.connect(":memory:")
    con.execute("""CREATE TABLE kajian (id, judul, tanggal, provinsi, kabupaten_kota, kecamatan, lat, lon,
                   lahan_relokasi, share_url, fetched_at)""")
    rows = [("a", "A", "2026-01-01", "JAWA BARAT", "KABUPATEN GARUT", "X", -7.20, 107.90, 0, "u", "t"),
            ("b", "B", "2026-02-01", "JAWA BARAT", "KABUPATEN GARUT", "Y", -7.25, 107.90, 1, "u", "t"),
            ("c", "C", "2026-03-01", "JAWA BARAT", "KABUPATEN CIANJUR", "Z", None, None, 0, "u", "t")]
    con.executemany("INSERT INTO kajian VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    return con


def test_kajian_sekitar_urut_terdekat(db):
    h = kajian_sekitar(-7.26, 107.90, 10, con=db)
    assert [x["id"] for x in h["hasil"]] == ["b", "a"]
    assert h["hasil"][0]["jarak_km"] < h["hasil"][1]["jarak_km"]
    assert h["turunan"] is True and "2 dari 3" in h["catatan"]


def test_kajian_sekitar_radius_dan_input(db):
    assert kajian_sekitar(-7.26, 107.90, 2, con=db)["jumlah"] == 1
    with pytest.raises(ValueError):
        kajian_sekitar(-7.26, 107.90, 500, con=db)
    with pytest.raises(ValueError):
        kajian_sekitar(40.0, 107.90, 5, con=db)


def test_sebaran_kabupaten(db):
    s = sebaran_kabupaten(db)
    assert s[0]["kabupaten_kota"] == "KABUPATEN GARUT" and s[0]["jumlah_kajian"] == 2
    assert s[0]["lahan_relokasi"] == 1 and s[0]["kejadian_gerakan_tanah"] == 1


def test_lapisan_prakiraan_bulan_wib():
    # 31 Des 2026 20.00 UTC = 1 Jan 2027 03.00 WIB
    assert lapisan_prakiraan(datetime(2026, 12, 31, 20, tzinfo=timezone.utc)) == "pmbgi:prakiraan_2027_01"


def _fixture_fetcher(path, params):
    name = "wms_prakiraan_garut.json" if "prakiraan" in params["layers"] else "wms_zkgt_garut.json"
    return 200, json.loads((FIX / name).read_text(encoding="utf-8"))


def test_zona_resmi_verbatim():
    z = zona_resmi(-7.4673, 107.8864, fetcher=_fixture_fetcher,
                   waktu=datetime(2026, 12, 11, tzinfo=timezone.utc))
    prak = z["hasil"][1]
    assert prak["lapisan"] == "pmbgi:prakiraan_2026_12" and prak["status"] == "ada_zona"
    nilai = {t["label"]: t["nilai"] for t in prak["zona"][0]["tampil"]}
    assert nilai["Zona prakiraan bulan ini"] == "Tinggi"   # nilai PVMBG, tidak diubah
    assert z["sumber"] == "MAGMA Indonesia, PVMBG"


def test_zona_resmi_gagal_tertutup():
    def rusak(path, params):
        raise ConnectionError("proxy mati")
    z = zona_resmi(-7.4673, 107.8864, fetcher=rusak)
    assert all(h["status"] == "tidak_dapat_diperiksa" for h in z["hasil"])


def test_bagian_rekomendasi_dipotong_dari_judul_terakhir_sampai_penutup():
    from gerakantanah.kajian import bagian_rekomendasi
    d = ("Pendahuluan\n4. Kesimpulan dan Rekomendasi\nKesimpulan: lereng terjal.\nRekomendasi Teknis :\n"
         "Masyarakat agar waspada saat hujan;\nMenata saluran air.\n"
         "Tanggapan ini bisa di unduh/ di download di www.vsi.esdm.go.id.\nFoto 1. Lokasi")
    assert bagian_rekomendasi(d) == "Masyarakat agar waspada saat hujan;\nMenata saluran air."


def test_bagian_rekomendasi_gagal_tertutup():
    from gerakantanah.kajian import bagian_rekomendasi
    assert bagian_rekomendasi("Kalimat ini menyebut direkomendasikan tapi tanpa judul bagian.") is None
