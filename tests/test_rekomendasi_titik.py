import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from lensa import rekomendasi_titik as rt

FIX = Path(__file__).parent / "fixtures"
J = lambda n: json.loads((FIX / n).read_text(encoding="utf-8"))
SEKARANG = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
REK_SMR = ("1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, "
           "sejauh 13 km dari puncak (pusat erupsi). 2. Tidak beraktivitas dalam radius 5 Km dari "
           "kawah/puncak Gunung Api Semeru karena rawan terhadap bahaya lontaran batu (pijar).")
TERLARANG = ["prediksi", "aman", "berbahaya", "meningkat", "menurun", "tinggi", "normal", "waspada",
             "siaga", "awas", "tidak biasa", "rawan", "berisiko", "stabil"]


class FakeGW:
    """Gateway palsu: ga_rek menyebut Semeru; lapisan lain tanpa zona."""
    def __init__(self, garek=True):
        self.garek = garek

    def get(self, path, params=None, *, auth=False, max_age_s=None):
        if params["layers"] == "pmbgi:ga_rek" and self.garek:
            return 200, J("wms_garek_semeru.json")
        return 200, {"type": "FeatureCollection", "features": []}


class FakeSumber:
    def __init__(self, umur_s=60, gagal=False):
        self.umur_s = umur_s
        self.gagal = gagal

    def gunung_api(self):
        if self.gagal:
            raise LookupError("tidak ada")
        return [{"code": "SMR", "nama": "Semeru", "lat": -8.108, "lon": 112.922},
                {"code": "BRO", "nama": "Bromo", "lat": -7.942, "lon": 112.95},
                {"code": "AGU", "nama": "Agung", "lat": -8.342, "lon": 115.508},
                {"code": "XXX", "nama": "Tanpa Koordinat", "lat": None, "lon": None}]

    def rekomendasi_terbaru(self, code):
        if code == "SMR":
            diambil = (SEKARANG - timedelta(seconds=self.umur_s)).isoformat()
            return {"teks": REK_SMR, "tanggal": "2026-12-12", "noticenumber": "2026SMR2330",
                    "diambil": diambil, "source_url": "https://magma.esdm.go.id/x"}
        return None


def _cek(**kw):
    return rt.cek_titik_lengkap(FakeGW(), -8.0, 112.95, FakeSumber(**kw.pop("sumber", {})),
                                sekarang=SEKARANG, **kw)


def test_rekomendasi_tampil_verbatim_dan_urut_jarak():
    g = _cek()["gunung_api_terdekat"]
    assert g["status"] == "ada"
    assert [x["code"] for x in g["daftar"]][0] == "SMR"      # disebut pada peta zona didahulukan
    smr = g["daftar"][0]
    assert smr["disebut_pada_peta_zona"] is True
    assert smr["rekomendasi"]["tampil"] is True
    assert smr["rekomendasi"]["teks_verbatim"] == REK_SMR     # persis, tanpa parafrase
    assert smr["rekomendasi"]["sumber"] == "MAGMA Indonesia, PVMBG"
    assert "Agung" not in [x["nama"] for x in g["daftar"]]    # di luar radius 50 km


def test_jarak_terstruktur_hanya_butir_yakin_dan_berlabel_turunan():
    smr = _cek()["gunung_api_terdekat"]["daftar"][0]
    assert [(j["nilai_km"], j["bentuk"], j["makna"]) for j in smr["jarak_terstruktur"]] == [
        (13.0, "sektoral", "larangan"), (5.0, "radius", "larangan")]
    assert smr["turunan"] is True and "bukan informasi resmi" in smr["catatan_turunan"]


def test_tanpa_kesimpulan_atas_titik_dan_tanpa_status():
    h = _cek()
    g = h["gunung_api_terdekat"]
    for it in g["daftar"]:
        assert not {"level", "status", "dalam_radius", "di_dalam_zona"} & set(it)
        assert not {"level", "status_gunung"} & set(it["rekomendasi"])
    assert "bukan kanal peringatan resmi" in g["catatan"]
    assert "STSAPI" not in json.dumps(h)


def test_rekomendasi_kedaluwarsa_disembunyikan():
    smr = _cek(sumber={"umur_s": 3600})["gunung_api_terdekat"]["daftar"][0]
    r = smr["rekomendasi"]
    assert r["tampil"] is False and r["kedaluwarsa"] is True
    assert "teks_verbatim" not in r and "lihat MAGMA" in r["alasan"]
    assert "jarak_terstruktur" not in smr


def test_mode_beku_menampilkan_dengan_label():
    smr = _cek(sumber={"umur_s": 86400}, mode_beku=True)["gunung_api_terdekat"]["daftar"][0]
    r = smr["rekomendasi"]
    assert r["tampil"] is True and r["kedaluwarsa"] is True
    assert r["label_data"].startswith("Data per ")


def test_sumber_gagal_adalah_tidak_dapat_diperiksa_bukan_tidak_ada():
    g = _cek(sumber={"gagal": True})["gunung_api_terdekat"]
    assert g["status"] == "tidak_dapat_diperiksa" and g["daftar"] == []


def test_tidak_ada_gunung_dalam_radius():
    h = rt.cek_titik_lengkap(FakeGW(garek=False), -6.2, 106.8, FakeSumber(), sekarang=SEKARANG)
    g = h["gunung_api_terdekat"]
    assert g["status"] == "tidak_ada_dalam_radius"
    assert g["terdekat"]["code"] in {"SMR", "BRO", "AGU"} and g["terdekat"]["jarak_km"] > 50
    assert "bukan penilaian atas titik" in g["catatan"]


def test_rekomendasi_belum_tersedia():
    smr = _cek()["gunung_api_terdekat"]["daftar"]
    bro = next(x for x in smr if x["code"] == "BRO")
    assert bro["rekomendasi"] == {"tampil": False, "alasan": "laporan belum tersedia — lihat MAGMA"}


def test_teks_buatan_lensa_tanpa_kata_terlarang():
    h = _cek(sumber={"umur_s": 3600})
    g = h["gunung_api_terdekat"]
    buatan = [g["catatan"], rt.CATATAN, rt.TURUNAN] + [x["rekomendasi"].get("alasan", "") for x in g["daftar"]]
    for t in buatan:
        for w in TERLARANG:
            assert not re.search(rf"\b{w}\b", t, re.I), f"'{w}' di: {t}"


def test_sumber_lensa_db_skema_a():
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE volcano (code TEXT, nama TEXT, lat REAL, lon REAL);
        CREATE TABLE var_report (noticenumber TEXT, code TEXT, tanggal TEXT, rekomendasi TEXT,
                                 source_url TEXT, fetched_at TEXT);
    """)
    con.execute("INSERT INTO volcano VALUES ('SMR','Semeru',-8.108,112.922)")
    con.execute("INSERT INTO var_report VALUES ('2026SMR1','SMR','2026-12-11','lama','u','2026-12-11T00:00:00+00:00')")
    con.execute("INSERT INTO var_report VALUES ('2026SMR2','SMR','2026-12-12',?,'u',?)",
                (REK_SMR, (SEKARANG - timedelta(seconds=30)).isoformat()))
    s = rt.SumberLensaDB(con)
    g = rt.gunung_sekitar(-8.0, 112.95, s, sekarang=SEKARANG)
    assert g["daftar"][0]["rekomendasi"]["teks_verbatim"] == REK_SMR     # laporan terbaru, bukan yang lama
