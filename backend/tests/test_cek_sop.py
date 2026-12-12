import datetime as dt
import sqlite3

import pytest

from app import config
from app.services.cek_sop import RiwayatTidakAda, cek_sop, diff_kata

KOLOM = (
    "code, versi_ke, hash, sama_dengan_versi, teks_verbatim, mulai_noticenumber, mulai_tanggal, "
    "terakhir_noticenumber, terakhir_tanggal, jumlah_laporan, share_url, entitas_json, "
    "celah_arsip_sebelum, fetched_at"
)


@pytest.fixture
def arsip(tmp_path, monkeypatch):
    path = tmp_path / "versi.sqlite"
    con = sqlite3.connect(path)
    con.execute(f"CREATE TABLE rekomendasi_versi ({KOLOM})")
    rows = [
        # versi_ke sengaja tidak kronologis, seperti di arsip Merapi.
        ("XYZ", 2, "a", None, "Radius 3 km dari puncak.", "1", "2024-01-01", "2", "2024-03-01", 10, "u1", '{"jarak": ["3 km"]}', 0, "2026-12-11T00:00:00+00:00"),
        ("XYZ", 1, "b", None, "Radius 5 km dari puncak.", "3", "2024-03-02", "4", "2024-06-01", 8, "u2", '{"jarak": ["5 km"]}', 0, "2026-12-11T00:00:00+00:00"),
        ("XYZ", 3, "a", 2, "Radius 3 km dari puncak.", "5", "2024-08-01", "6", "2024-12-01", 4, "u3", '{"jarak": ["3 km"]}', 1, "2026-12-11T00:00:00+00:00"),
    ]
    con.executemany(f"INSERT INTO rekomendasi_versi ({KOLOM}) VALUES ({','.join('?' * 14)})", rows)
    con.commit()
    con.close()
    monkeypatch.setattr(config, "VERSI_DB_PATH", path)
    return path


def test_versi_berlaku_dan_jumlah_perubahan(arsip):
    h = cek_sop("xyz", dt.date(2024, 2, 15))
    assert h["berlaku_saat_sop"]["mulai_tanggal"] == "2024-01-01"
    assert h["jumlah_perubahan"] == 2
    assert h["perubahan_terakhir"] == "2024-08-01"
    # Teks kembali ke versi lama: dihitung sebagai perubahan, tapi teksnya sama dengan terkini.
    assert h["teks_sama_dengan_terkini"] is True
    assert h["jarak_terkini"] == ["3 km"]


def test_celah_arsip_dicatat(arsip):
    h = cek_sop("XYZ", dt.date(2024, 7, 1))
    assert h["berlaku_saat_sop"]["mulai_tanggal"] == "2024-03-02"
    assert h["jumlah_perubahan"] == 1
    assert "celah" in h["catatan_arsip"]


def test_sebelum_arsip_tidak_menebak(arsip):
    h = cek_sop("XYZ", dt.date(2023, 1, 1))
    assert h["berlaku_saat_sop"] is None
    assert h["jumlah_perubahan"] is None
    assert h["catatan_arsip"]


def test_gunung_tanpa_riwayat(arsip):
    with pytest.raises(RiwayatTidakAda):
        cek_sop("ABC", dt.date(2024, 1, 1))


def test_diff_kata():
    ops = diff_kata("Radius 3 km dari puncak.", "Radius 5 km dari puncak.")
    assert {"op": "hapus", "teks": "3"} in ops
    assert {"op": "tambah", "teks": "5"} in ops
