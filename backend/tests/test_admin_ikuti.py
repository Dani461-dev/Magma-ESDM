"""Admin BPBD (akun per pegawai, wilayah, audit, draf) dan Ikuti tempat (riwayat, langganan push)."""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import config, db
from app.routers import admin, ikuti
from app.services import admin_auth, push

SANDI = "kata-sandi-uji-panjang"
GARUT = "32.05.01.1001"
GARUT_TANPA_TITIK = "32.05.01.1099"
LUMAJANG = "35.08.01.2001"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "uji.sqlite3")
    monkeypatch.setattr(db, "_conn", None)
    monkeypatch.setattr(config, "VAPID_PUBLIC_KEY", "")
    monkeypatch.setattr(config, "VAPID_PRIVATE_KEY", "")
    monkeypatch.setattr(admin_auth, "_gagal", {})
    db.upsert_desa(
        [
            {"kode": GARUT, "nama": "Kota Kulon", "provinsi": "Jawa Barat", "kabupaten": "Kabupaten Garut", "kecamatan": "Garut Kota", "lat": -7.2245, "lon": 107.9070},
            {"kode": GARUT_TANPA_TITIK, "nama": "Tanpa Titik", "provinsi": "Jawa Barat", "kabupaten": "Kabupaten Garut", "kecamatan": "Garut Kota", "lat": None, "lon": None},
            {"kode": LUMAJANG, "nama": "Sumbermujur", "provinsi": "Jawa Timur", "kabupaten": "Kabupaten Lumajang", "kecamatan": "Candipuro", "lat": -8.1, "lon": 113.0},
        ]
    )
    garut = db.buat_instansi("BPBD Garut", "Kabupaten Garut")
    lumajang = db.buat_instansi("BPBD Lumajang", "Kabupaten Lumajang")
    h = admin_auth.buat_hash(SANDI)
    db.buat_akun(garut, "budi", "Budi", "koordinator", h, wajib_ganti=False)
    db.buat_akun(garut, "siti", "Siti", "petugas", h, wajib_ganti=False)
    db.buat_akun(lumajang, "andi", "Andi", "koordinator", h, wajib_ganti=False)
    app = FastAPI()
    app.include_router(admin.router)
    app.include_router(ikuti.router)
    with TestClient(app) as c:
        yield c
    db._conn.close()


def _masuk(client, username="siti", sandi=SANDI) -> dict[str, str]:
    r = client.post("/api/admin/masuk", json={"username": username, "password": sandi})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['data']['token']}"}


def test_hash_scrypt_cocok_dan_tidak_cocok():
    h = admin_auth.buat_hash("rahasia-sekali-123")
    assert h.startswith("scrypt:") and "$" not in h and "rahasia" not in h
    assert admin_auth.cocok("rahasia-sekali-123", h)
    assert not admin_auth.cocok("salah", h)
    assert not admin_auth.cocok("x", "bukan-format")
    # format lama dengan pemisah "$" tetap diterima
    assert admin_auth.cocok("rahasia-sekali-123", h.replace(":", "$"))


def test_fungsi_admin_wajib_login(client):
    for path in ("/api/admin/tinjauan", "/api/admin/audit", "/api/admin/saya", "/api/admin/draf", "/api/admin/petugas"):
        assert client.get(path).status_code == 401, path
    assert client.post("/api/admin/tinjauan", json={"desa_kode": GARUT}).status_code == 401
    assert client.post("/api/admin/petugas", json={"nama": "Eko", "username": "eko"}).status_code == 401
    assert client.get("/api/admin/audit", headers={"Authorization": "Bearer token-palsu"}).status_code == 401


def test_admin_mati_tanpa_akun(client):
    db._connection().execute("DELETE FROM petugas_akun")
    db._connection().commit()
    assert client.get("/api/admin/status").json()["data"]["aktif"] is False
    assert client.post("/api/admin/masuk", json={"username": "siti", "password": SANDI}).status_code == 503


def test_login_salah_dibatasi_dan_diaudit(client):
    for _ in range(admin_auth.BATAS_GAGAL):
        r = client.post("/api/admin/masuk", json={"username": "siti", "password": "salah"})
        assert r.status_code == 401
    assert client.post("/api/admin/masuk", json={"username": "siti", "password": SANDI}).status_code == 429
    aksi = [a["aksi"] for a in db.daftar_audit()]
    assert aksi.count("masuk_gagal") == admin_auth.BATAS_GAGAL and "masuk_ditolak_terkunci" in aksi
    assert all("salah" not in str(a.get("detail")) for a in db.daftar_audit())


def test_pesan_sama_untuk_username_tak_dikenal_dan_sandi_salah(client):
    a = client.post("/api/admin/masuk", json={"username": "tidak-ada", "password": SANDI})
    b = client.post("/api/admin/masuk", json={"username": "siti", "password": "salah"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_token_disimpan_sebagai_hash_dan_keluar_mencabut(client):
    hdr = _masuk(client)
    token = hdr["Authorization"].split()[1]
    rows = db._connection().execute("SELECT token_hash FROM admin_sesi").fetchall()
    assert rows and all(token not in r["token_hash"] for r in rows)
    saya = client.get("/api/admin/saya", headers=hdr).json()["data"]
    assert saya["petugas"] == "Siti (BPBD Garut)" and saya["peran"] == "petugas" and saya["kabupaten"] == "Kabupaten Garut"
    assert client.post("/api/admin/keluar", headers=hdr).status_code == 200
    assert client.get("/api/admin/saya", headers=hdr).status_code == 401


def test_sandi_sementara_wajib_diganti(client):
    kb = _masuk(client, "budi")
    baru = client.post("/api/admin/petugas", headers=kb, json={"nama": "Eko Prasetyo", "username": "eko", "peran": "petugas"})
    assert baru.status_code == 200
    sementara = baru.json()["data"]["sandi_sementara"]
    assert len(sementara) == 12
    # hanya hash yang tersimpan, bukan kata sandi sementaranya
    assert sementara not in db.get_akun_by_username("eko")["password_hash"]

    eko = _masuk(client, "eko", sementara)
    assert client.get("/api/admin/saya", headers=eko).json()["data"]["wajib_ganti"] is True
    assert client.get("/api/admin/draf", headers=eko).status_code == 403
    assert client.post("/api/admin/ganti-sandi", headers=eko, json={"sandi_lama": "keliru", "sandi_baru": "Garut-Aman-26"}).status_code == 401
    assert client.post("/api/admin/ganti-sandi", headers=eko, json={"sandi_lama": sementara, "sandi_baru": "pendek"}).status_code == 422
    assert client.post("/api/admin/ganti-sandi", headers=eko, json={"sandi_lama": sementara, "sandi_baru": "1234567890"}).status_code == 422
    assert client.post("/api/admin/ganti-sandi", headers=eko, json={"sandi_lama": sementara, "sandi_baru": "Garut-Aman-26"}).status_code == 200
    assert client.get("/api/admin/draf", headers=eko).status_code == 200
    assert client.post("/api/admin/masuk", json={"username": "eko", "password": sementara}).status_code == 401
    assert client.post("/api/admin/masuk", json={"username": "eko", "password": "Garut-Aman-26"}).status_code == 200


def test_hanya_koordinator_kelola_petugas(client):
    siti = _masuk(client, "siti")
    assert client.get("/api/admin/petugas", headers=siti).status_code == 403
    assert client.post("/api/admin/petugas", headers=siti, json={"nama": "Eko", "username": "eko"}).status_code == 403

    kb = _masuk(client, "budi")
    daftar = client.get("/api/admin/petugas", headers=kb).json()["data"]["hasil"]
    assert {a["username"] for a in daftar} == {"budi", "siti"}  # akun instansi lain tidak terlihat
    assert all("password_hash" not in a for a in daftar)
    assert client.post("/api/admin/petugas", headers=kb, json={"nama": "Siti Lagi", "username": "SITI"}).status_code == 422
    assert client.post("/api/admin/petugas", headers=kb, json={"nama": "Siti Lagi", "username": "siti"}).status_code == 409


def test_nonaktifkan_petugas_langsung_kehilangan_akses(client):
    siti = _masuk(client, "siti")
    kb = _masuk(client, "budi")
    siti_id = db.get_akun_by_username("siti")["id"]
    assert client.get("/api/admin/draf", headers=siti).status_code == 200
    assert client.post(f"/api/admin/petugas/{siti_id}/aktif", headers=kb, json={"aktif": False}).status_code == 200
    assert client.get("/api/admin/draf", headers=siti).status_code == 401  # sesi yang sedang berjalan pun ditolak
    assert client.post("/api/admin/masuk", json={"username": "siti", "password": SANDI}).status_code == 401
    assert client.post(f"/api/admin/petugas/{siti_id}/aktif", headers=kb, json={"aktif": True}).status_code == 200
    assert client.post("/api/admin/masuk", json={"username": "siti", "password": SANDI}).status_code == 200


def test_koordinator_tidak_bisa_menyentuh_akun_instansi_lain_atau_dirinya(client):
    kb = _masuk(client, "budi")
    andi_id = db.get_akun_by_username("andi")["id"]
    budi_id = db.get_akun_by_username("budi")["id"]
    assert client.post(f"/api/admin/petugas/{andi_id}/aktif", headers=kb, json={"aktif": False}).status_code == 404
    assert client.post(f"/api/admin/petugas/{andi_id}/reset-sandi", headers=kb).status_code == 404
    assert client.post(f"/api/admin/petugas/{budi_id}/aktif", headers=kb, json={"aktif": False}).status_code == 422


def test_reset_sandi_mengeluarkan_sesi_dan_wajib_ganti(client):
    siti = _masuk(client, "siti")
    kb = _masuk(client, "budi")
    siti_id = db.get_akun_by_username("siti")["id"]
    sementara = client.post(f"/api/admin/petugas/{siti_id}/reset-sandi", headers=kb).json()["data"]["sandi_sementara"]
    assert client.get("/api/admin/saya", headers=siti).status_code == 401
    assert client.post("/api/admin/masuk", json={"username": "siti", "password": SANDI}).status_code == 401
    ulang = _masuk(client, "siti", sementara)
    assert client.get("/api/admin/saya", headers=ulang).json()["data"]["wajib_ganti"] is True


def test_persetujuan_lembar_hanya_di_wilayah_sendiri(client):
    siti = _masuk(client, "siti")
    r = client.post("/api/admin/tinjauan", headers=siti, json={"desa_kode": GARUT, "catatan": "Sudah dibacakan di balai desa"})
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["notifikasi"]["isi"].startswith("Lembar Desa Kota Kulon telah ditinjau BPBD Garut, ")
    assert data["notifikasi"]["isi"].endswith("Buka untuk membaca.")
    assert "#/app/lembar-desa?" in data["notifikasi"]["url"]
    assert data["push"]["penerima"] == 0  # push mati: riwayat tetap tersimpan

    publik = client.get("/api/tinjauan", params={"desa": GARUT}).json()["data"]
    assert GARUT in publik["status"] and len(publik["riwayat"]) == 1
    assert "petugas" not in publik["status"][GARUT]
    audit = db.daftar_audit()
    assert audit[0]["aksi"] == "setujui_lembar" and audit[0]["petugas"] == "Siti (BPBD Garut)" and audit[0]["sasaran"] == GARUT

    # BPBD Garut tidak bisa meninjau desa di Lumajang
    r = client.post("/api/admin/tinjauan", headers=siti, json={"desa_kode": LUMAJANG})
    assert r.status_code == 403 and "luar wilayah" in r.json()["detail"]


def test_desa_tanpa_titik_butuh_koordinat(client):
    hdr = _masuk(client)
    assert client.post("/api/admin/tinjauan", headers=hdr, json={"desa_kode": GARUT_TANPA_TITIK}).status_code == 422
    assert client.post("/api/admin/tinjauan", headers=hdr, json={"desa_kode": GARUT_TANPA_TITIK, "lat": -7.2, "lon": 107.9}).status_code == 200


def test_log_audit_satu_dashboard_per_instansi(client):
    siti, kb, andi = _masuk(client, "siti"), _masuk(client, "budi"), _masuk(client, "andi")
    client.post("/api/admin/tinjauan", headers=siti, json={"desa_kode": GARUT})
    client.post("/api/admin/tinjauan", headers=andi, json={"desa_kode": LUMAJANG})

    # Budi (rekan sekantor Siti) melihat tindakan Siti; Andi (instansi lain) tidak.
    punya_budi = client.get("/api/admin/audit", headers=kb).json()["data"]["hasil"]
    punya_andi = client.get("/api/admin/audit", headers=andi).json()["data"]["hasil"]
    assert any(a["aksi"] == "setujui_lembar" and a["petugas"] == "Siti (BPBD Garut)" for a in punya_budi)
    assert all("Garut" not in (a["petugas"] or "") for a in punya_andi)
    assert [t["desa_nama"] for t in client.get("/api/admin/tinjauan", headers=kb).json()["data"]["hasil"]] == ["Kota Kulon"]
    assert [t["desa_nama"] for t in client.get("/api/admin/tinjauan", headers=andi).json()["data"]["hasil"]] == ["Sumbermujur"]


def test_cocokkan_nama_lalu_terdekat(client):
    r = client.post("/api/ikuti/cocokkan", json={"nama": "Desa Kota Kulon", "kabupaten": "Garut"}).json()
    assert r["data"]["desa"]["kode"] == GARUT and r["data"]["desa"]["cara"] == "nama"
    r = client.post("/api/ikuti/cocokkan", json={"lat": -7.23, "lon": 107.91}).json()
    assert r["data"]["desa"]["cara"] == "terdekat"
    r = client.post("/api/ikuti/cocokkan", json={"lat": -8.5, "lon": 110.0}).json()
    assert r["data"]["desa"] is None


def test_langganan_push_aman(client, monkeypatch):
    monkeypatch.setattr(config, "VAPID_PUBLIC_KEY", "pub")
    monkeypatch.setattr(config, "VAPID_PRIVATE_KEY", "priv")
    keys = {"p256dh": "B" * 87, "auth": "a" * 22}
    # endpoint bukan layanan push dikenal ditolak (mencegah SSRF)
    for ep in ("http://fcm.googleapis.com/fcm/send/x", "https://169.254.169.254/latest", "https://evil.example/fcm.googleapis.com"):
        r = client.post("/api/push/langganan", json={"endpoint": ep, "keys": keys, "desa": [GARUT]})
        assert r.status_code == 422, ep
    ep = "https://fcm.googleapis.com/fcm/send/abcdefghijklmnop"
    r = client.post("/api/push/langganan", json={"endpoint": ep, "keys": keys, "desa": [GARUT] * 2})
    assert r.status_code == 200 and r.json()["data"]["jumlah_tempat"] == 1
    r = client.post("/api/push/langganan", json={"endpoint": ep, "keys": keys, "desa": [f"32.05.01.10{i:02d}" for i in range(6)]})
    assert r.status_code == 422  # maksimal 5 tempat
    assert len(db.langganan_untuk_desa(GARUT)) == 1

    terkirim = []
    monkeypatch.setattr(push, "_kirim_satu", lambda lg, muatan: terkirim.append(lg["endpoint"]) or "terkirim")
    r = client.post("/api/admin/tinjauan", headers=_masuk(client), json={"desa_kode": GARUT})
    assert r.json()["data"]["push"] == {"terkirim": 1, "kedaluwarsa": 0, "gagal": 0, "penerima": 1}
    assert terkirim == [ep]

    assert client.post("/api/push/berhenti", json={"endpoint": ep}).json()["data"]["dihapus"] is True
    assert db.langganan_untuk_desa(GARUT) == []


def test_langganan_ditolak_bila_push_mati(client):
    r = client.post(
        "/api/push/langganan",
        json={"endpoint": "https://fcm.googleapis.com/fcm/send/abcdefghijklmnop", "keys": {"p256dh": "B" * 87, "auth": "a" * 22}, "desa": [GARUT]},
    )
    assert r.status_code == 503


def _draf_uji(kabupaten_gunung="Garut", kunci="rek:PAP:uji") -> int:
    assert db.simpan_draf(
        {
            "kunci": kunci,
            "jenis": "rekomendasi",
            "kode_gunung": "PAP",
            "nama_gunung": "Papandayan",
            "kabupaten_gunung": kabupaten_gunung,
            "judul": "Rekomendasi PVMBG untuk Gunung Papandayan berubah",
            "kutipan_pvmbg": "Masyarakat tidak beraktivitas dalam radius 2 km dari kawah.",
            "kutipan_lama": "Masyarakat tidak beraktivitas dalam radius 1 km dari kawah.",
            "ringkasan": ["Jarak berubah dari 1 km menjadi 2 km"],
            "tanggal_sumber": "2026-12-12",
            "desa": [{"kode": GARUT, "nama": "Kota Kulon", "kabupaten": "Kabupaten Garut", "alasan": "uji"}] if "Garut" in kabupaten_gunung else [],
        }
    )
    # kejadian yang sama tidak dibuatkan draf kedua
    assert not db.simpan_draf({"kunci": kunci, "jenis": "rekomendasi", "judul": "x"})
    return db.daftar_draf(None)[0]["id"]


def test_draf_wajib_login_dan_tidak_publik_sebelum_disetujui(client):
    draf_id = _draf_uji()
    assert client.get("/api/admin/draf").status_code == 401
    body = {"catatan_bpbd": "Titik kumpul di balai desa.", "desa": [GARUT]}
    assert client.post(f"/api/admin/draf/{draf_id}/setujui", json=body).status_code == 401
    assert client.get(f"/api/laporan-bpbd/{draf_id}").status_code == 404


def test_draf_hanya_terlihat_oleh_instansi_terdampak(client):
    draf_id = _draf_uji()
    garut, lumajang = _masuk(client, "siti"), _masuk(client, "andi")
    assert [d["id"] for d in client.get("/api/admin/draf", headers=garut).json()["data"]["hasil"]] == [draf_id]
    assert client.get("/api/admin/draf", headers=lumajang).json()["data"]["hasil"] == []
    body = {"catatan_bpbd": "Titik kumpul di balai desa.", "desa": [LUMAJANG]}
    assert client.post(f"/api/admin/draf/{draf_id}/setujui", headers=lumajang, json=body).status_code == 404
    assert client.post(f"/api/admin/draf/{draf_id}/tolak", headers=lumajang, json={"alasan": "bukan wilayah kami"}).status_code == 404


def test_setujui_draf_kirim_ke_pengikut(client, monkeypatch):
    monkeypatch.setattr(config, "VAPID_PUBLIC_KEY", "pub")
    monkeypatch.setattr(config, "VAPID_PRIVATE_KEY", "priv")
    keys = {"p256dh": "B" * 87, "auth": "a" * 22}
    ep = "https://fcm.googleapis.com/fcm/send/pengikut-satu"
    client.post("/api/push/langganan", json={"endpoint": ep, "keys": keys, "desa": [GARUT, GARUT_TANPA_TITIK]})
    terkirim = []
    monkeypatch.setattr(push, "_kirim_satu", lambda lg, muatan: terkirim.append((lg["endpoint"], muatan)) or "terkirim")

    draf_id = _draf_uji()
    siti = _masuk(client, "siti")
    body = {"catatan_bpbd": "Titik kumpul: Balai Desa Kota Kulon. Posko 0262-000.", "desa": [GARUT, GARUT_TANPA_TITIK]}
    r = client.post(f"/api/admin/draf/{draf_id}/setujui", headers=siti, json=body)
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["jumlah_desa"] == 2
    # satu perangkat yang mengikuti dua desa terdampak hanya menerima satu notifikasi
    assert data["push"]["penerima"] == 1 and len(terkirim) == 1
    # nama instansi berasal dari akun di server, bukan dari isian petugas
    assert "BPBD Garut: Titik kumpul" in data["isi"]

    assert client.post(f"/api/admin/draf/{draf_id}/setujui", headers=siti, json=body).status_code == 409

    publik = client.get(f"/api/laporan-bpbd/{draf_id}").json()["data"]
    assert publik["kutipan_pvmbg"] == "Masyarakat tidak beraktivitas dalam radius 2 km dari kawah."
    assert publik["instansi"] == "BPBD Garut" and publik["catatan_bpbd"].startswith("Titik kumpul") and "petugas" not in publik
    riwayat = client.get("/api/tinjauan", params={"desa": GARUT_TANPA_TITIK}).json()["data"]["riwayat"]
    assert riwayat and riwayat[0]["url"].endswith(f"/laporan-bpbd/{draf_id}")
    assert db.daftar_audit()[0]["aksi"] == "setujui_draf"


def test_setujui_draf_tolak_desa_di_luar_wilayah(client):
    draf_id = _draf_uji()
    siti = _masuk(client, "siti")
    r = client.post(f"/api/admin/draf/{draf_id}/setujui", headers=siti, json={"catatan_bpbd": "Titik kumpul di balai desa.", "desa": [GARUT, LUMAJANG]})
    assert r.status_code == 403 and "Sumbermujur" in r.json()["detail"]
    assert client.get(f"/api/laporan-bpbd/{draf_id}").status_code == 404  # tidak ada yang terkirim


def test_tolak_draf_dan_hanya_terlihat_oleh_yang_menolak(client):
    draf_id = _draf_uji()
    siti = _masuk(client, "siti")
    assert client.post(f"/api/admin/draf/{draf_id}/tolak", headers=siti, json={"alasan": "Sudah disampaikan lewat surat"}).status_code == 200
    assert client.get(f"/api/laporan-bpbd/{draf_id}").status_code == 404
    assert client.get("/api/admin/draf", headers=siti).json()["data"]["hasil"] == []
    assert [d["id"] for d in client.get("/api/admin/draf?status=ditolak", headers=siti).json()["data"]["hasil"]] == [draf_id]
    assert client.get("/api/admin/draf?status=ditolak", headers=_masuk(client, "andi")).json()["data"]["hasil"] == []
    assert "tolak_draf" in [a["aksi"] for a in db.daftar_audit()]


def test_radius_terdampak_dari_teks():
    from app.services import deteksi

    assert deteksi.radius_terdampak("dalam radius 5 km dan sejauh 13 km") == 18.0
    assert deteksi.radius_terdampak("tanpa angka jarak") == deteksi.RADIUS_CADANGAN_KM
    assert deteksi.radius_terdampak("sejauh 40 km") == deteksi.RADIUS_MAKS_KM
