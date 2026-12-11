import pytest

from gunungapi.ekstraksi_rekomendasi import ekstrak
from gunungapi.evaluate_entitas import load_teks
from gunungapi.evaluate_konteks import load_label

TEKS = load_teks()
LABEL = {**load_label("konteks_dev.tsv"), **load_label("konteks_test.tsv")}


@pytest.mark.parametrize("rid", sorted(LABEL))
def test_golden_konteks_dan_sasaran(rid):
    e = ekstrak(TEKS[rid]["teks"])
    pred = [(j["nilai_km"], j["konteks"]) for j in e["jarak_km"]]
    assert pred == LABEL[rid]["jarak"]
    assert set(e["sasaran"]) == LABEL[rid]["sasaran"]


def test_semeru_terkini():
    e = ekstrak(TEKS["R32"]["teks"])
    assert [(j["nilai_km"], j["konteks"]) for j in e["jarak_km"]] == [
        (13.0, "sektoral"), (0.5, "sempadan_sungai"), (17.0, "jangkauan_bahaya"), (5.0, "radius")]


def test_gagal_tertutup_tanpa_kata_kunci():
    e = ekstrak("Masyarakat tidak beraktivitas sejauh 4 km dari puncak.")
    assert e["jarak_km"][0]["yakin"] is False and e["jarak_km"][0]["konteks"] is None


def test_frekuensi_dan_tanggal_bukan_jarak():
    e = ekstrak("Radio pada frekuensi 165.075 Mhz. Hingga 24 Agustus 2022 status tetap.")
    assert e["jarak_km"] == []


def test_meter_dikonversi_ke_km():
    e = ekstrak("Tidak beraktivitas dalam radius 500 meter dari kawah.")
    assert e["jarak_km"][0]["nilai_km"] == 0.5 and e["jarak_km"][0]["konteks"] == "radius"


def test_ditandai_turunan():
    assert ekstrak("radius 3 km")["turunan"] is True
