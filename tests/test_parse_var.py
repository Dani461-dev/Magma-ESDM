"""Uji golden parser kalimat gempa: semua 150 kalimat berlabel + kasus gagal-aman."""
import pytest

from gunungapi.evaluate import load_labels, load_sentences, same
from gunungapi.parse_var import FIELDS, parse_kalimat, parse_laporan

SENT = load_sentences()
GOLD = {**load_labels("label_dev.tsv"), **load_labels("label_test.tsv")}


@pytest.mark.parametrize("sid", sorted(GOLD))
def test_golden(sid):
    p = parse_kalimat(SENT[sid]["kalimat"])
    g = GOLD[sid]
    assert p["yakin"], p["alasan"]
    assert p["nihil"] == g["nihil"]
    for f in FIELDS:
        assert same(p[f], g[f]), f"{sid} {f}: parser={p[f]} label={g[f]}"


@pytest.mark.parametrize("kalimat,alasan", [
    # angka yang tidak dikenal -> tidak boleh yakin
    ("3 kali gempa Hembusan dengan amplitudo 2.0-5.0 mm dan frekuensi 4.5 Hz.", "tidak terbaca"),
    # min > max -> tidak boleh yakin
    ("2 kali gempa Guguran dengan amplitudo 9.0-3.0 mm dan lama gempa 10.0-20.0 detik.", "amp_min > amp_max"),
    # tidak ada jenis
    ("12 kali dengan amplitudo 3.0 mm.", "jenis"),
    # kalimat bebas tanpa pola
    ("Terekam getaran sebanyak 5 kali.", "jenis"),
])
def test_gagal_aman(kalimat, alasan):
    p = parse_kalimat(kalimat)
    assert not p["yakin"]
    assert any(alasan in a for a in p["alasan"])


def test_jenis_baru_ditandai_perlu_tinjauan():
    p = parse_kalimat("2 kali gempa Spasmodik dengan amplitudo 3.0-4.0 mm dan lama gempa 20.0-30.0 detik.")
    assert p["yakin"] and not p["jenis_dikenal"]
    assert p["jenis"] == "Spasmodik"
    assert any("perlu tinjauan" in a for a in p["alasan"])


def test_amplitudo_kosong_tidak_ditebak():
    p = parse_kalimat("1 kali gempa Tektonik Lokal dengan amplitudo  mm, S-P 6.6 detik dan lama gempa 23.3 detik.")
    assert p["yakin"] and p["amp_min"] is None and p["amp_max"] is None
    assert p["sp_min"] == 6.6


def test_desimal_koma():
    p = parse_kalimat("3 kali gempa Hembusan dengan amplitudo 1,5-4,0 mm dan lama gempa 10-12 detik.")
    assert p["yakin"] and p["amp_min"] == 1.5 and p["amp_max"] == 4.0


def test_parse_laporan_kosong():
    assert parse_laporan(None) == []
    assert parse_laporan(["", "  "]) == []
