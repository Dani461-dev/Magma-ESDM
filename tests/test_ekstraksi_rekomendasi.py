import pytest

from gunungapi.ekstraksi_rekomendasi import ekstrak
from gunungapi.evaluate_konteks import load_label, load_teks_semua

TEKS = load_teks_semua()
LABEL = {**load_label("konteks_v2_dev.tsv"), **load_label("konteks_v2_test.tsv")}


@pytest.mark.parametrize("rid", sorted(LABEL))
def test_golden_bentuk_makna_dan_sasaran(rid):
    e = ekstrak(TEKS[rid]["teks"])
    pred = [(j["nilai_km"], j["bentuk"], j["makna"]) for j in e["jarak_km"]]
    assert pred == LABEL[rid]["jarak"]
    assert set(e["sasaran"]) == LABEL[rid]["sasaran"]


def _ringkas(rid):
    return [(j["nilai_km"], j["bentuk"], j["makna"], j["sektor"], j["sungai"], j["batas"])
            for j in ekstrak(TEKS[rid]["teks"])["jarak_km"]]


def test_merapi_sektor_sungai_dan_maksimal():
    # tinjauan manusia 12 Des 2026: empat angka pertama sektoral, radius lontaran terpisah
    assert _ringkas("R11") == [
        (5.0, "sektoral", "potensi_bahaya", "selatan-barat daya", ["Boyong"], "maksimal"),
        (7.0, "sektoral", "potensi_bahaya", "selatan-barat daya", ["Bedog", "Krasak", "Bebeng"], "maksimal"),
        (3.0, "sektoral", "potensi_bahaya", "tenggara", ["Woro"], "maksimal"),
        (5.0, "sektoral", "potensi_bahaya", "tenggara", ["Gendol"], None),
        (3.0, "radius", "potensi_bahaya", None, [], None)]


def test_merapi_sungai_setelah_angka():
    r = _ringkas("R08")
    assert r[0][4] == ["Woro"]
    assert r[1][4] == ["Gendol", "Kuning", "Boyong", "Bedog", "Krasak", "Bebeng", "Putih"]


def test_semeru_terkini():
    r = _ringkas("R32")
    assert [x[:3] for x in r] == [
        (13.0, "sektoral", "larangan"), (0.5, "sempadan_sungai", "larangan"),
        (17.0, "tidak_dinyatakan", "potensi_bahaya"), (5.0, "radius", "larangan")]
    assert r[0][3] == "tenggara" and r[0][4] == ["Kobokan"]


def test_bentuk_dan_makna_tidak_dicampur():
    # angka sama (3 km), wilayah berbeda: sektor sungai vs radius dari puncak
    e = ekstrak("Potensi bahaya berupa awanpanas pada sektor tenggara meliputi Sungai Woro sejauh "
                "maksimal 3 km. Lontaran material dapat menjangkau radius 3 km dari puncak.")
    a, b = e["jarak_km"]
    assert (a["bentuk"], b["bentuk"]) == ("sektoral", "radius")
    assert a["makna"] == b["makna"] == "potensi_bahaya"


def test_pembolehan_bukan_larangan():
    e = ekstrak("Area dalam radius 3 km agar tidak ada aktivitas. Masyarakat dapat beraktivitas "
                "seperti biasa di luar radius 3 km dari puncak.")
    assert [j["makna"] for j in e["jarak_km"]] == ["larangan", "pembolehan"]
    e = ekstrak("Masyarakat tidak diperbolehkan beraktivitas di dalam radius 500 meter.")
    assert e["jarak_km"][0]["makna"] == "larangan"


def test_gagal_tertutup_tanpa_kata_kunci():
    e = ekstrak("Masyarakat tidak beraktivitas sejauh 4 km dari puncak.")
    j = e["jarak_km"][0]
    assert j["yakin"] is False and j["bentuk"] is None


def test_frekuensi_dan_tanggal_bukan_jarak():
    e = ekstrak("Radio pada frekuensi 165.075 Mhz. Hingga 24 Agustus 2022 status tetap.")
    assert e["jarak_km"] == []


def test_meter_dikonversi_ke_km():
    e = ekstrak("Tidak beraktivitas dalam radius 500 meter dari kawah.")
    assert e["jarak_km"][0]["nilai_km"] == 0.5 and e["jarak_km"][0]["bentuk"] == "radius"


def test_ditandai_turunan():
    assert ekstrak("radius 3 km")["turunan"] is True
