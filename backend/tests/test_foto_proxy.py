"""Proxy foto pengamatan: hanya pola alamat foto VAR yang diteruskan (tanpa jaringan)."""
from fastapi.testclient import TestClient

from app.main import app
from app.routers.foto import _POLA_BERKAS

SAH = [
    "https://magma.vsi.esdm.go.id/img/ga/SMR/SMR202612130000.png",
    "https://vsi.esdm.go.id/data/api/files/d2328e0c-f3a4-4317-9839-2dce68faa522",
]
DITOLAK = [
    "http://magma.vsi.esdm.go.id/img/ga/SMR/SMR202612130000.png",  # bukan https
    "https://evil.example.com/img/ga/SMR/SMR202612130000.png",  # host lain
    "https://magma.vsi.esdm.go.id/admin/x.png",  # path lain
    "https://magma.vsi.esdm.go.id/img/ga/SMR/../../etc/passwd",
    "https://vsi.esdm.go.id/data/api/files/abc",
    "https://magma.vsi.esdm.go.id.evil.com/img/ga/SMR/SMR202612130000.png",
]


def test_pola_berkas_hanya_alamat_foto_var():
    for url in SAH:
        assert any(p.match(url) for p in _POLA_BERKAS), url
    for url in DITOLAK:
        assert not any(p.match(url) for p in _POLA_BERKAS), url


def test_endpoint_berkas_menolak_alamat_lain():
    with TestClient(app) as client:
        for url in DITOLAK:
            assert client.get("/api/foto-pengamatan/berkas", params={"url": url}).status_code == 400


def test_kode_tidak_valid_ditolak():
    with TestClient(app) as client:
        assert client.get("/api/foto-pengamatan/S1/info").status_code == 422
