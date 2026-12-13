"""Mode status: live, cache (gagal-tertutup), dan beku (snapshot setelah akses API berakhir)."""
import asyncio
import time

import pytest

from app import status

GUNUNG = [{"ga_code": "XYZ", "ga_nama_gapi": "Gunung Contoh"}]
STATUS_DATE = {"latest": [{"level": 3, "status": "Level III (Siaga)", "daftar_gunungapi": ["Gunung Contoh"]}]}


def _pasang(monkeypatch, *, stale: bool, umur: float, kredensial: bool):
    async def fetch_json(path, ttl=60):
        data = GUNUNG if path.endswith("/list") else STATUS_DATE
        return {"data": data, "fetched_at": time.time() - umur, "is_stale": stale}

    monkeypatch.setattr(status.gateway, "fetch_json", fetch_json)
    monkeypatch.setattr(status.gateway, "token_status", lambda: {"hasCredentials": kredensial})


def _jalankan():
    return asyncio.run(status.status_payload())


def test_live_menampilkan_status(monkeypatch):
    _pasang(monkeypatch, stale=False, umur=10, kredensial=True)
    p = _jalankan()
    assert p["mode"] == "live" and p["terverifikasi"] is True
    assert p["gunung"][0]["status_teks"] == "Level III (Siaga)"


def test_cache_lama_tetap_tampil_dengan_penanda_usang(monkeypatch):
    _pasang(monkeypatch, stale=True, umur=3600, kredensial=True)
    p = _jalankan()
    assert p["mode"] == "cache" and p["terverifikasi"] is False
    assert p["gunung"][0]["status_teks"] == "Level III (Siaga)"
    assert p["gunung"][0]["status_usang"] is True
    assert p["ambil_terakhir"]
    assert p["pesan"]


@pytest.mark.parametrize("umur", [60, 86400 * 30])
def test_beku_menampilkan_snapshot_dengan_banner(monkeypatch, umur):
    _pasang(monkeypatch, stale=True, umur=umur, kredensial=False)
    p = _jalankan()
    assert p["mode"] == "beku" and p["snapshot"] is True and p["terverifikasi"] is False
    assert p["gunung"][0]["status_teks"] == "Level III (Siaga)"
    assert "Cek MAGMA" in p["snapshot_label"]
