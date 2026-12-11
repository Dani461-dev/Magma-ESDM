"""Teks buatan Lensa di modul gunung api tidak boleh memuat kata penilaian/prediksi
atau nama level resmi (status hanya boleh tampil dari status_resmi())."""
import re

from gunungapi.build_kartu import teks_kartu
from gunungapi.glosarium import ISTILAH_UKUR, PENJELASAN

TERLARANG = ["prediksi", "aman", "berbahaya", "bahaya", "meningkat", "menurun", "tinggi",
             "normal", "waspada", "siaga", "awas", "tidak biasa", "rawan", "berisiko"]


def _cek(teks: str):
    for w in TERLARANG:
        assert not re.search(rf"\b{w}\b", teks, re.I), f"kata terlarang '{w}' di: {teks}"


def test_glosarium():
    for t in [*PENJELASAN.values(), *ISTILAH_UKUR.values()]:
        _cek(t)


def test_template_kartu_tanpa_kutipan():
    kartu = {"nama": "X", "code": "XXX", "jenis_laporan": "6 Jam", "tanggal": "2026-01-01",
             "periode": "00:00-06:00 WIB", "noticenumber": "1", "rekomendasi_verbatim": "",
             "pembanding_label": "sejak 2026-01-01"}
    baris = [{"tampilkan": "angka", "jumlah": 3, "jenis": "Hembusan", "kalimat_asli": "",
              "penjelasan": PENJELASAN["Hembusan"], "penjelasan_sumber": "s",
              "median_jumlah": 2, "maks_jumlah": 5, "n_pembanding": 10}]
    _cek(teks_kartu(kartu, baris))
