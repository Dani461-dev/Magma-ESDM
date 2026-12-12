import csv
import io
import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from lensa import fasilitas as fas
from lensa import lembar

FIX = Path(__file__).parent / "fixtures"
J = lambda n: json.loads((FIX / n).read_text(encoding="utf-8"))
SEKARANG = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
TERLARANG = ["prediksi", "aman", "berbahaya", "meningkat", "menurun", "tinggi", "normal", "waspada",
             "siaga", "awas", "tidak biasa", "rawan", "berisiko", "prioritas", "stabil"]
REK_SMR = "1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km."


def fetcher_zkgt(path, params):
    if params["layers"] == "pmbgi:zkgt_indonesia":
        return 200, J("wms_zkgt_garut.json")
    return 200, {"type": "FeatureCollection", "features": []}


def fetcher_mati(path, params):
    raise ConnectionError("mati")


@pytest.fixture()
def con(tmp_path):
    c = sqlite3.connect(":memory:")
    fas.simpan_osm(c, fas.muat_osm(FIX / "osm_mini.json"))
    c.executescript("""
        CREATE TABLE kajian (id TEXT, judul TEXT, tanggal TEXT, kabupaten_kota TEXT, kecamatan TEXT,
            lat REAL, lon REAL, lahan_relokasi INTEGER, share_url TEXT, fetched_at TEXT,
            rekomendasi_teks TEXT, rekomendasi_sumber TEXT);
        CREATE TABLE rekomendasi_versi_unik (code TEXT, urutan INTEGER, teks_verbatim TEXT,
            pertama_tanggal TEXT, terakhir_tanggal TEXT, jumlah_laporan INTEGER, berganti_ganti INTEGER,
            celah_arsip_sebelum INTEGER, share_url TEXT);
    """)
    c.execute("INSERT INTO kajian VALUES ('k1','Kajian A','2026-01-02','Garut','Cikajang',-7.47,107.70,0,"
              "'https://m/k1','2026-12-11','Perbaiki drainase.','api')")
    c.execute("INSERT INTO kajian VALUES ('k2','Kajian B','2026-02-02','Garut','Pakenjeng',-7.48,107.71,1,"
              "'https://m/k2','2026-12-11',NULL,NULL)")
    c.commit()
    return c


class SumberGunungKosong:
    def gunung_api(self):
        return []

    def rekomendasi_terbaru(self, code):
        return None


# ------------------------------------------------------------------ fasilitas
def test_klasifikasi_dan_muat_osm():
    d = fas.muat_osm(FIX / "osm_mini.json")
    assert {x["osm_id"]: x["jenis"] for x in d} == {
        "node/1": "rumah_sakit", "way/2": "puskesmas_klinik", "node/3": "puskesmas_klinik",
        "node/4": "sekolah", "node/5": "kantor_desa", "node/6": "titik_kumpul", "node/8": "rumah_sakit"}
    assert next(x for x in d if x["osm_id"] == "way/2")["lat"] == -7.472    # titik tengah


def test_cocokkan_zona_hanya_kesehatan_dan_sekali(con):
    n = {"panggilan": 0}

    def f(path, params):
        n["panggilan"] += 1
        return fetcher_zkgt(path, params)

    r1 = fas.cocokkan_zona(con, f)
    assert n["panggilan"] == 4                      # 2 rumah sakit + 2 puskesmas/klinik, tanpa sekolah
    assert r1 == {"ada_zona": 4}
    r2 = fas.cocokkan_zona(con, f)
    assert n["panggilan"] == 4 and r2 == {"dilewati": 4}   # tidak ditarik ulang
    with pytest.raises(ValueError):
        fas.cocokkan_zona(con, f, jenis=("sekolah",))


def test_zona_gagal_bukan_tidak_ada_zona(con):
    fas.cocokkan_zona(con, fetcher_mati)
    h = fas.fasilitas_sekitar(-7.47, 107.70, 2, con=con)
    kes = [x for x in h["hasil"] if x["jenis"] in fas.JENIS_KESEHATAN]
    assert kes and all(x["zona"]["status"] == "tidak_dapat_diperiksa" for x in kes)


def test_sekitar_radius_jenis_dan_label(con):
    fas.cocokkan_zona(con, fetcher_zkgt)
    h = fas.fasilitas_sekitar(-7.47, 107.70, 2, jenis="rumah_sakit,sekolah", con=con)
    assert {x["jenis"] for x in h["hasil"]} == {"rumah_sakit", "sekolah"}
    assert all(x["osm_id"] != "node/8" for x in h["hasil"])       # di luar radius
    assert h["label"].startswith("Data fasilitas dari OpenStreetMap")
    rs = next(x for x in h["hasil"] if x["osm_id"] == "node/1")
    assert rs["zona"]["kelas"] == "Menengah" and rs["zona"]["sumber"] == "MAGMA Indonesia, PVMBG"
    sek = next(x for x in h["hasil"] if x["jenis"] == "sekolah")
    assert sek["zona"] == {"status": "belum_dicocokkan"}           # sekolah tidak dicocokkan
    with pytest.raises(ValueError):
        fas.fasilitas_sekitar(-7.47, 107.70, 2, jenis="mal", con=con)


def test_titik_kumpul_berlabel_bukan_penetapan_bpbd(con):
    h = fas.fasilitas_sekitar(-7.47, 107.70, 2, jenis="titik_kumpul", con=con)
    assert "belum tentu ditetapkan BPBD" in h["hasil"][0]["label"]


def test_ringkasan_deskriptif_tanpa_penilaian(con):
    fas.cocokkan_zona(con, fetcher_zkgt)
    h = fas.fasilitas_sekitar(-7.47, 107.70, 2, con=con)
    r = fas.ringkasan_zona(h["hasil"])
    assert "2 puskesmas/klinik berada di Zona Kerentanan Gerakan Tanah kelas Menengah (resmi PVMBG)" in r
    for t in r + [fas.CATATAN_BPBD, fas.LABEL_OSM, fas.LABEL_KUMPUL]:
        for w in TERLARANG:
            assert not re.search(rf"\b{w}\b", t, re.I), f"'{w}' di: {t}"


def test_csv_aman_dari_injeksi_formula_dan_beratribusi(con):
    fas.cocokkan_zona(con, fetcher_zkgt)
    d = fas.data_daftar_fasilitas(-7.47, 107.70, 2, con=con, sekarang=SEKARANG)
    rows = list(csv.DictReader(io.StringIO(fas.daftar_csv(d))))
    assert list(rows[0]) == fas.KOLOM_CSV
    assert not any(r["nama"].startswith(("=", "+", "-", "@")) for r in rows)
    assert any(r["nama"].startswith("'=HYPERLINK") for r in rows)
    assert all(r["sumber_fasilitas"] == "OpenStreetMap (ODbL)" and "mungkin tidak lengkap" in r["catatan"]
               for r in rows)
    assert d["tanggal_cetak"].startswith("2026-12-12") and "Cek MAGMA untuk informasi terkini." in d["kalimat_wajib"]


# ------------------------------------------------------------------ Lembar Desa
def _desa(con, fetcher=fetcher_zkgt, **kw):
    return lembar.data_lembar_desa(-7.47, 107.70, nama="Desa Contoh", con=con, fetcher=fetcher,
                                   sumber_gunung=kw.pop("sumber_gunung", SumberGunungKosong()),
                                   sekarang=SEKARANG, **kw)


def test_lembar_desa_lengkap(con):
    fas.cocokkan_zona(con, fetcher_zkgt)
    d = _desa(con)
    assert d["nama"] == "Desa Contoh" and d["tanggal_cetak"].startswith("2026-12-12")
    assert d["kajian_sekitar"]["jumlah"] == 2
    k1 = next(x for x in d["kajian_sekitar"]["hasil"] if x["id"] == "k1")
    assert k1["rekomendasi_asli"] == "Perbaiki drainase." and k1["rekomendasi_tampil"] is True
    k2 = next(x for x in d["kajian_sekitar"]["hasil"] if x["id"] == "k2")
    assert k2["lahan_relokasi"] is True and k2["rekomendasi_asli"] is None
    assert any(l["nama_lapisan"] == "Zona Kerentanan Gerakan Tanah" for l in d["zona_resmi"]["lapisan"])
    assert d["fasilitas"]["status"] == "ada" and d["fasilitas"]["ringkasan_zona"]
    assert d["kasus_mirip"] == {"status": "belum_tersedia"}
    assert "Lembar ini bukan peringatan resmi PVMBG." in d["kalimat_wajib"]
    assert "tidak disimpan" in d["privasi"]
    assert d["turunan"] is True and "bukan informasi resmi" in d["catatan_turunan"]


def test_lembar_desa_kajian_kosong_berlabel_jujur(con):
    d = lembar.data_lembar_desa(-6.2, 106.8, con=con, fetcher=fetcher_zkgt, sumber_gunung=SumberGunungKosong(),
                                sekarang=SEKARANG)
    assert d["kajian_sekitar"]["status"] == "kosong"
    assert "ketiadaan kajian tidak berarti tidak ada bahaya" in d["kajian_sekitar"]["label_kosong"]


def test_lembar_desa_gagal_tertutup_per_bagian(con):
    d = _desa(con, fetcher=fetcher_mati)
    # zona WMS gagal -> tiap lapisan 'tidak_dapat_diperiksa', bagian lain tetap terisi
    statuses = {l["status"] for l in d["zona_resmi"]["lapisan"]}
    assert statuses == {"tidak_dapat_diperiksa"}
    assert d["kajian_sekitar"]["jumlah"] == 2
    d2 = _desa(con, sumber_gunung=object())          # sumber gunung rusak
    assert d2["gunung_api_terdekat"]["status"] == "tidak_dapat_diperiksa"


def test_kontak_bpbd_tidak_diisi_dari_tebakan(tmp_path, monkeypatch):
    f = tmp_path / "kontak.json"
    f.write_text(json.dumps({"garut": {"nama": "BPBD Kabupaten Garut", "telepon": None, "sumber_url": None,
                                       "diambil": None}}), encoding="utf-8")
    monkeypatch.setattr(lembar, "KONTAK_BPBD", f)
    assert lembar.kontak_bpbd("Garut")["status"] == "belum_diisi"
    assert lembar.kontak_bpbd(None)["status"] == "belum_diisi"


def test_lembar_desa_teks_buatan_tanpa_kata_terlarang(con):
    d = _desa(con)
    buatan = [lembar.LABEL_KAJIAN_KOSONG, lembar.TURUNAN, *lembar.KALIMAT_CETAK, d["privasi"],
              d["kajian_sekitar"]["catatan"], d["fasilitas"]["catatan"]]
    for t in buatan:
        for w in TERLARANG:
            assert not re.search(rf"\b{w}\b", t, re.I), f"'{w}' di: {t}"


# ------------------------------------------------------------------ Lembar Perubahan
def _unik(*teks):
    return [{"urutan": i, "teks_verbatim": t, "pertama_tanggal": f"2026-0{i}-01",
             "terakhir_tanggal": f"2026-0{i}-28", "jumlah_laporan": 3, "berganti_ganti": False,
             "celah_arsip_sebelum": False, "share_url": "https://magma/x"} for i, t in enumerate(teks, 1)]


def test_lembar_perubahan_lama_vs_baru():
    lama = "1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 20 km dari puncak."
    baru = "1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km dari puncak."
    d = lembar.data_lembar_perubahan("SMR", _unik(lama, baru), nama_gunung="Semeru", sekarang=SEKARANG)
    assert d["baru"]["teks_verbatim"] == baru and d["lama"]["teks_verbatim"] == lama      # verbatim
    assert d["perubahan_entitas"]["jarak"] == {"dihapus": ["20 km"], "ditambah": ["13 km"]}
    assert [j["nilai_km"] for j in d["perubahan_field"]["dihapus"]] == [20.0]
    assert [j["nilai_km"] for j in d["perubahan_field"]["ditambah"]] == [13.0]
    assert any(p["op"] == "hapus" and p["teks"] == "20" for p in d["perubahan_teks"])
    assert d["tanggal_cetak"].startswith("2026-12-12")
    assert "Cek MAGMA untuk informasi terkini." in d["kalimat_wajib"] and d["jumlah_versi"] == 2


def test_lembar_perubahan_satu_versi_dan_kosong():
    d = lembar.data_lembar_perubahan("SMR", _unik("radius 3 km"), sekarang=SEKARANG)
    assert d["lama"] is None and "belum ada perubahan" in d["catatan"]
    k = lembar.data_lembar_perubahan("SMR", [], sekarang=SEKARANG)
    assert k["status"] == "belum_tersedia" and "lihat MAGMA" in k["catatan"]


def test_lembar_perubahan_peringatan_berganti_ganti():
    u = _unik("radius 3 km dari puncak", "radius 5 km dari puncak")
    u[1]["berganti_ganti"] = True
    d = lembar.data_lembar_perubahan("SMR", u, sekarang=SEKARANG)
    assert any("berganti-ganti" in p for p in d["peringatan_data"])


def test_muat_versi_unik_dari_tabel_b(con):
    con.execute("INSERT INTO rekomendasi_versi_unik VALUES ('SMR',1,'a','2026-01-01','2026-01-02',1,0,0,'u')")
    con.execute("INSERT INTO rekomendasi_versi_unik VALUES ('SMR',2,'b','2026-01-02','2026-01-03',1,0,0,'u')")
    v = lembar.muat_versi_unik(con, "SMR")
    assert [x["urutan"] for x in v] == [1, 2] and v[1]["teks_verbatim"] == "b"


# ------------------------------------------------------------------ kasus mirip di Lembar Desa
class _PencariPalsu:
    def __init__(self, ids, gagal=False):
        self.idx = {i: n for n, i in enumerate(ids)}
        self.gagal = gagal

    def kasus_mirip(self, id_kajian, metode):
        if self.gagal:
            raise RuntimeError("embedding rusak")
        return {"status": "ada", "metode": metode, "kasus": [{"id": "z"}], "turunan": True}


def test_lembar_desa_kasus_mirip_dari_kajian_terdekat_yang_ada_di_korpus(con):
    d = _desa(con, pencari_kasus=_PencariPalsu(["k2"]))     # k1 tidak punya bagian kejadian
    assert d["kasus_mirip"]["status"] == "ada" and d["kasus_mirip"]["berdasarkan_kajian"]["id"] == "k2"


def test_lembar_desa_kasus_mirip_tidak_tersedia_jika_kajian_tidak_di_korpus(con):
    d = _desa(con, pencari_kasus=_PencariPalsu([]))
    assert d["kasus_mirip"]["status"] == "tidak_tersedia" and d["kasus_mirip"]["turunan"] is True


def test_lembar_desa_kasus_mirip_gagal_tertutup(con):
    d = _desa(con, pencari_kasus=_PencariPalsu(["k1"], gagal=True))
    assert d["kasus_mirip"]["status"] == "tidak_dapat_diperiksa"
    assert d["kasus_mirip"].get("kasus") is None


def test_kontak_bpbd_kunci_tanpa_awalan_dan_hanya_bila_lengkap(tmp_path, monkeypatch):
    f = tmp_path / "kontak.json"
    f.write_text(json.dumps({
        "garut": {"nama": "BPBD Kabupaten Garut", "telepon": "(0262) 000", "sumber_url": "https://contoh.go.id/k",
                  "diambil": "2026-12-12"},
        "cianjur": {"nama": "BPBD Kabupaten Cianjur", "telepon": "123", "sumber_url": None, "diambil": None},
    }), encoding="utf-8")
    monkeypatch.setattr(lembar, "KONTAK_BPBD", f)
    for nama in ("Garut", "garut", "KABUPATEN GARUT", "Kabupaten  Garut", "Kab. Garut"):
        r = lembar.kontak_bpbd(nama)
        assert r["status"] == "ada" and r["telepon"] == "(0262) 000" and r["sumber_url"].startswith("https://")
    assert lembar.kontak_bpbd("Cianjur")["status"] == "belum_diisi"      # nomor tanpa sumber tidak dipakai
    assert lembar.kontak_bpbd("Wilayah Lain")["status"] == "belum_diisi"


def test_kontak_bpbd_json_rusak_gagal_tertutup_dengan_pesan(tmp_path, monkeypatch):
    f = tmp_path / "kontak.json"
    f.write_text('"garut": {"telepon": "1"}', encoding="utf-8")      # kurung kurawal luar hilang
    monkeypatch.setattr(lembar, "KONTAK_BPBD", f)
    r = lembar.kontak_bpbd("Garut")
    assert r["status"] == "belum_diisi" and "tidak terbaca" in r["catatan"]


def test_berkas_kontak_bpbd_asli_valid_dan_nomor_wajib_bersumber():
    from pathlib import Path
    p = Path(lembar.KONTAK_BPBD)
    if not p.exists():
        return                       # CI tanpa data/: tidak ada yang diperiksa
    d = json.loads(p.read_text(encoding="utf-8"))
    for k, v in d.items():
        if k.startswith("_"):
            continue
        if v.get("telepon"):
            assert v.get("sumber_url") and v.get("diambil"), f"{k}: nomor tanpa sumber_url/diambil tidak akan ditampilkan"
