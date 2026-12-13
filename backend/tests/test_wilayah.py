"""Menu wilayah bertingkat dan titik desa (titik resmi, cache, perkiraan, tidak ketemu)."""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import config, db
from app.routers import wilayah
from app.services import geokode

GARUT = "32.05.01.1001"
LUMAJANG = "35.08.03.2003"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "uji.sqlite3")
    monkeypatch.setattr(db, "_conn", None)
    monkeypatch.setattr(wilayah, "_riwayat", wilayah.defaultdict(wilayah.deque))
    db.upsert_desa(
        [
            {"kode": GARUT, "nama": "Kota Kulon", "provinsi": "Jawa Barat", "kabupaten": "Kabupaten Garut", "kecamatan": "Garut Kota", "lat": -7.2245, "lon": 107.9070},
            {"kode": LUMAJANG, "nama": "Candipuro", "provinsi": "Jawa Timur", "kabupaten": "Kabupaten Lumajang", "kecamatan": "Candipuro", "lat": None, "lon": None},
        ]
    )
    app = FastAPI()
    app.include_router(wilayah.router)
    with TestClient(app) as c:
        yield c
    db._conn.close()


def test_menu_bertingkat(client):
    assert [x["nama"] for x in client.get("/api/wilayah?tingkat=provinsi").json()["data"]["pilihan"]] == ["Jawa Barat", "Jawa Timur"]
    kab = client.get("/api/wilayah", params={"tingkat": "kabupaten", "provinsi": "Jawa Timur"}).json()["data"]["pilihan"]
    assert [x["nama"] for x in kab] == ["Kabupaten Lumajang"]
    desa = client.get("/api/wilayah", params={"tingkat": "desa", "provinsi": "Jawa Timur", "kabupaten": "Kabupaten Lumajang", "kecamatan": "Candipuro"}).json()["data"]["pilihan"]
    assert desa == [{"kode": LUMAJANG, "nama": "Candipuro", "ada_titik": 0}]


def test_tingkat_tanpa_induk_ditolak(client):
    assert client.get("/api/wilayah?tingkat=kabupaten").status_code == 422
    assert client.get("/api/wilayah", params={"tingkat": "desa", "provinsi": "X", "kabupaten": "Y"}).status_code == 422


def test_titik_resmi_tidak_memanggil_layanan_luar(client, monkeypatch):
    monkeypatch.setattr(geokode, "_cari", lambda *a, **k: pytest.fail("tidak boleh ke layanan luar"))
    d = client.get("/api/wilayah/titik", params={"kode": GARUT}).json()["data"]
    assert d["ditemukan"] and d["resmi"] and d["tingkat"] == "desa"


def test_titik_perkiraan_disimpan_dan_diberi_label(client, monkeypatch):
    panggilan = []

    def palsu(q, wajib):
        panggilan.append(q)
        return (-8.18, 113.07) if q.startswith("Candipuro, Candipuro") else None

    monkeypatch.setattr(geokode, "_cari", palsu)
    d = client.get("/api/wilayah/titik", params={"kode": LUMAJANG}).json()["data"]
    assert d["ditemukan"] and not d["resmi"] and d["tingkat"] == "desa" and "bukan titik resmi" in d["catatan"]
    client.get("/api/wilayah/titik", params={"kode": LUMAJANG})
    assert len(panggilan) == 1  # panggilan kedua dari cache


def test_turun_ke_kecamatan_lalu_kabupaten_dan_tidak_ketemu(client, monkeypatch):
    monkeypatch.setattr(geokode, "_cari", lambda q, wajib: (-8.0, 113.0) if q == "Candipuro, Kabupaten Lumajang, Jawa Timur" else None)
    d = client.get("/api/wilayah/titik", params={"kode": LUMAJANG}).json()["data"]
    assert d["tingkat"] == "kecamatan" and "kecamatan" in d["catatan"]
    monkeypatch.setattr(geokode, "_cari", lambda q, wajib: None)
    with db._lock:
        db._connection().execute("DELETE FROM wilayah_titik")
        db._connection().commit()
    d = client.get("/api/wilayah/titik", params={"kode": LUMAJANG}).json()["data"]
    assert d["ditemukan"] is False and "peta" in d["pesan"]


def test_batas_per_menit_hanya_untuk_pencarian_luar(client, monkeypatch):
    monkeypatch.setattr(geokode, "_cari", lambda q, wajib: None)
    monkeypatch.setattr(wilayah, "BATAS_TITIK_PER_MENIT", 2)
    for _ in range(5):
        assert client.get("/api/wilayah/titik", params={"kode": GARUT}).status_code == 200  # titik resmi tidak dibatasi
    assert client.get("/api/wilayah/titik", params={"kode": LUMAJANG}).status_code == 200
    assert client.get("/api/wilayah/titik", params={"kode": LUMAJANG}).status_code == 200
    assert client.get("/api/wilayah/titik", params={"kode": LUMAJANG}).status_code == 429


def test_cocokkan_abaikan_keterangan_titik_perkiraan(client):
    """Nama "Desa X (titik perkiraan)" dari pencarian OSM tetap cocok ke desa X."""
    from app.routers import ikuti

    app = FastAPI()
    app.include_router(ikuti.router)
    with TestClient(app) as c:
        r = c.post("/api/ikuti/cocokkan", json={"nama": "Desa Candipuro (titik perkiraan)", "kabupaten": "Kabupaten Lumajang"})
    assert r.json()["data"]["desa"]["kode"] == LUMAJANG
