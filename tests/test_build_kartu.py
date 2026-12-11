from gunungapi.build_kartu import teks_kartu
from gunungapi.glosarium import PENJELASAN

KARTU = {"nama": "Semeru", "code": "SMR", "jenis_laporan": "6 Jam", "tanggal": "2026-12-11",
         "periode": "12:00-18:00 WIB", "noticenumber": "1", "rekomendasi_verbatim": "Rekomendasi asli"}
BARIS = [{"kalimat_asli": "29 kali gempa Letusan/Erupsi dengan amplitudo 11.0-25.0 mm.",
          "jenis": "Letusan/Erupsi", "penjelasan": PENJELASAN["Letusan/Erupsi"], "penjelasan_sumber": "s"}]


def test_kartu_menampilkan_kalimat_asli_dan_glosarium():
    t = teks_kartu(KARTU, BARIS)
    assert BARIS[0]["kalimat_asli"] in t
    assert PENJELASAN["Letusan/Erupsi"] in t


def test_tanpa_statistik_pembanding():
    t = teks_kartu(KARTU, BARIS).lower()
    for w in ("median", "tertinggi", "rata-rata"):
        assert w not in t
