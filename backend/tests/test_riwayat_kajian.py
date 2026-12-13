import sqlite3

from app import config
from app.services import kajian as kajian_mod
from app.services.riwayat import susun_riwayat

TEKS_A = "1. Masyarakat tidak beraktivitas dalam radius 3 km dari puncak."
TEKS_B = "1. Masyarakat tidak beraktivitas dalam radius 5 km dari puncak."


def _arsip(tmp_path, baris):
    path = tmp_path / "snapshot.sqlite"
    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE rekomendasi_versi (code, versi_ke, sama_dengan_versi, teks_verbatim, "
        "mulai_noticenumber, mulai_tanggal, terakhir_noticenumber, terakhir_tanggal, "
        "jumlah_laporan, share_url, perubahan_entitas_json, celah_arsip_sebelum)"
    )
    for i, (teks, mulai, akhir, n) in enumerate(baris, start=1):
        con.execute(
            "INSERT INTO rekomendasi_versi VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            ("XYZ", i, None, teks, f"{mulai}0000", mulai, f"{akhir}0000", akhir, n, None, None, 0),
        )
    con.commit()
    con.close()
    return path


def test_teks_bergantian_dihitung_sebagai_dua_versi(tmp_path, monkeypatch):
    path = _arsip(
        tmp_path,
        [
            (TEKS_A, "2024-01-01", "2024-02-01", 30),
            (TEKS_B, "2024-02-02", "2024-02-03", 2),
            (TEKS_A, "2024-02-04", "2024-03-01", 20),
        ],
    )
    monkeypatch.setattr(config, "VERSI_DB_PATH", path)
    r = susun_riwayat("XYZ", [])
    assert r["sumber"] == "arsip"
    assert r["ringkasan"]["jumlah_versi"] == 2
    assert r["ringkasan"]["jumlah_pergantian"] == 2
    sekarang = [v for v in r["versi"] if v["berlaku_sekarang"]]
    assert len(sekarang) == 1 and sekarang[0]["teks"] == TEKS_A
    assert sekarang[0]["dipakai_bergantian"] is True
    # Lembar Perubahan membandingkan pergantian terakhir yang benar-benar terjadi: B -> A.
    assert r["masa_sebelumnya"]["teks"] == TEKS_B
    assert r["masa_sekarang"]["teks"] == TEKS_A


def test_laporan_terbaru_memperpanjang_atau_menambah_versi(tmp_path, monkeypatch):
    path = _arsip(tmp_path, [(TEKS_A, "2024-01-01", "2024-02-01", 30)])
    monkeypatch.setattr(config, "VERSI_DB_PATH", path)
    sama = susun_riwayat("XYZ", [{"rekomendasi": TEKS_A, "tanggal": "2024-02-05 06:00", "noticenumber": "1"}])
    assert sama["ringkasan"]["jumlah_versi"] == 1
    assert sama["ringkasan"]["sampai_tanggal"] == "2024-02-05"
    baru = susun_riwayat("XYZ", [{"rekomendasi": TEKS_B, "tanggal": "2024-02-05 06:00", "noticenumber": "1"}])
    assert baru["ringkasan"]["jumlah_versi"] == 2
    assert baru["versi"][0]["teks"] == TEKS_B and baru["versi"][0]["perubahan"]["ditambah"]


def test_tanpa_arsip_laporan_berturut_dipadatkan(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "VERSI_DB_PATH", tmp_path / "tidak-ada.sqlite")
    laporan = [
        {"rekomendasi": TEKS_A, "tanggal": "2024-01-01", "noticenumber": "1"},
        {"rekomendasi": TEKS_A, "tanggal": "2024-01-02", "noticenumber": "2"},
        {"rekomendasi": TEKS_A, "tanggal": "2024-01-03", "noticenumber": "3"},
    ]
    r = susun_riwayat("XYZ", laporan)
    assert r["sumber"] == "laporan"
    assert r["ringkasan"]["jumlah_versi"] == 1
    assert r["versi"][0]["jumlah_laporan"] == 3


def test_kajian_tanpa_koordinat_ditemukan_lewat_kabupaten(monkeypatch):
    rows = [
        {"id": "a", "judul": "Kajian A", "lat": -7.2, "lon": 107.9, "kabupaten": "KABUPATEN GARUT"},
        {"id": "b", "judul": "Kajian B", "lat": None, "lon": None, "kabupaten": "KABUPATEN GARUT"},
        {"id": "c", "judul": "Kajian C", "lat": None, "lon": None, "kabupaten": "KOTA BANDUNG"},
    ]
    monkeypatch.setattr(kajian_mod.db, "list_kajian", lambda: rows)
    hasil = kajian_mod.kajian_sekitar(-7.2, 107.9, 10, kabupaten="Kabupaten Garut")
    assert [(h["id"], h["cocok"]) for h in hasil] == [("a", "jarak"), ("b", "kabupaten")]
    assert hasil[1]["jarak_km"] is None
    # Tanpa kabupaten: hanya yang bertitik.
    assert [h["id"] for h in kajian_mod.kajian_sekitar(-7.2, 107.9, 10)] == ["a"]
    assert kajian_mod.norm_wilayah("Kab. Garut") == "kabupaten garut"
    # Nama tanpa awalan (dari layanan lokasi) tetap cocok; nama berawalan tidak tertukar.
    assert [h["id"] for h in kajian_mod.kajian_sekitar(None, None, 10, kabupaten="GARUT")] == ["a", "b"]
    assert kajian_mod.kajian_sekitar(None, None, 10, kabupaten="Kabupaten Bandung") == []


def test_kasus_serupa_pakai_e5_lalu_kata(monkeypatch):
    from app.services import kajian as k

    rows = [
        {"id": "a", "judul": "Longsor Desa A", "kabupaten": "Garut", "rekomendasi": "tanam vegetasi lereng"},
        {"id": "b", "judul": "Longsor Desa B", "kabupaten": "Garut", "rekomendasi": "tanam vegetasi lereng"},
        {"id": "c", "judul": "Longsor Desa C", "kabupaten": "Cianjur", "rekomendasi": "relokasi warga"},
        {"id": "d", "judul": "Longsor Desa D", "kabupaten": "Bogor", "rekomendasi": "tanam vegetasi lereng"},
    ]
    monkeypatch.setattr(k.db, "list_kajian", lambda: rows)
    # Tetangga e5 dari kabupaten sama (b) dibuang walaupun skornya tertinggi.
    monkeypatch.setattr(k, "_tetangga_e5", lambda: {"a": [["b", 0.99], ["c", 0.9], ["d", 0.8]]})
    h = k.kasus_serupa("a")
    assert h["kode_metode"] == "e5"
    assert [x["id"] for x in h["kasus"]] == ["c", "d"]

    # Kajian tanpa embedding: kemiripan kata, tetap tanpa kabupaten yang sama.
    h = k.kasus_serupa("b")
    assert h["kode_metode"] == "kata"
    assert "a" not in [x["id"] for x in h["kasus"]]
    assert h["kasus"][0]["id"] == "d"


def test_ringkasan_ubah_bahasa_warga():
    from app.services.riwayat import ringkasan_ubah

    lama = {"jarak_km": [{"km": 5.0}, {"km": 3.0}], "sektor": ["barat daya"], "sungai": [], "sasaran": ["masyarakat"]}
    baru = {"jarak_km": [{"km": 2.0}], "sektor": ["tenggara"], "sungai": ["Besuk Kobokan"], "sasaran": ["masyarakat"]}
    r = ringkasan_ubah(lama, baru)
    assert r[0] == "Jarak 3 km dan 5 km menjadi 2 km"
    assert "Arah baru disebut: tenggara" in r
    assert "Arah barat daya tidak disebut lagi" in r
    assert "Sungai baru disebut: Besuk Kobokan" in r
    assert ringkasan_ubah(baru, baru) == []
