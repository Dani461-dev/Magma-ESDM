import pytest

from gunungapi.evaluate_entitas import JENIS, load_label, load_teks
from gunungapi.rekomendasi_versi import diff_kata, entitas, normalisasi, perubahan_entitas

TEKS = load_teks()
GOLD = {**load_label("entitas_dev.tsv"), **load_label("entitas_test.tsv")}

SMR = TEKS["R31"]["teks"]


@pytest.mark.parametrize("rid", sorted(GOLD))
def test_golden_entitas(rid):
    pred = entitas(TEKS[rid]["teks"])
    for j in JENIS:
        assert set(pred[j]) == GOLD[rid][j], f"{rid} {j}"


def test_entitas_semeru():
    e = entitas(SMR)
    assert e["jarak"] == ["13 km", "17 km", "5 km", "500 meter"]
    assert e["arah"] == ["tenggara"]
    assert e["sungai"] == ["Besuk Bang", "Besuk Kembar", "Besuk Kobokan", "Besuk Sat"]


def test_bukan_jarak():
    e = entitas("frekuensi 165.075 Mhz, telepon (0274) 514180, tanggal 24 Agustus 2022, 4 kali gempa")
    assert e == {"jarak": [], "arah": [], "sungai": []}


def test_arah_bukaan_bukan_arah():
    assert entitas("5 Km arah bukaan kawah")["arah"] == []


def test_perubahan_jarak_terdeteksi():
    baru = SMR.replace("sejauh 13 km", "sejauh 17 km").replace("hingga jarak 17 km", "hingga jarak 20 km")
    pe = perubahan_entitas(SMR, baru)
    assert pe["jarak"] == {"dihapus": ["13 km"], "ditambah": ["20 km"]}


def test_spasi_bukan_versi_baru():
    assert normalisasi(SMR) == normalisasi(SMR.replace(" ", "  ").replace("\n", " \n "))


def test_diff_tanpa_noise_spasi():
    d = diff_kata("a  b c", "a b d")
    assert [x for x in d if x["op"] != "sama"] == [{"op": "hapus", "teks": "c"}, {"op": "tambah", "teks": "d"}]
