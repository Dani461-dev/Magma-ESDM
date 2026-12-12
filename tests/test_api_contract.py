import json
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from lensa.app.main import app
from lensa.app.db import connect


UTC = timezone.utc


def setup_db(tmp_path, monkeypatch):
    db = tmp_path / "lensa.sqlite"
    monkeypatch.setenv("LENSA_DB_PATH", str(db))
    # reload app settings by patching module-level settings object
    from lensa.app import main as main_mod
    from lensa.app.config import Settings
    main_mod.settings = Settings(db_path=db)
    # also patch routers/services that imported get_settings? they call get_settings() per request mostly.
    return db


def seed_minimal(db):
    con = connect(db)
    now = datetime.now(UTC).isoformat()
    con.execute("INSERT INTO volcano(code,nama,lat,lon,elevation_m,smithsonian_id,province,district,updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                ("SMR", "Semeru", -8.108, 112.92, 3676, None, "Jawa Timur", "Lumajang", now))
    con.execute("""INSERT INTO volcano_status_snapshot(code,level,nama_level,tanggal,source_url,fetched_at,raw_json,is_current)
                VALUES (?,?,?,?,?,?,?,1)""",
                ("SMR", 2, "Waspada", "2026-12-12", "https://example.test/api/v2/volcano/list/status", now, "{}"))
    report = {
        "gunung_api": {"code": "SMR", "nama": "Semeru", "status": 2},
        "laporan_terakhir": {
            "noticenumber": "202612120600",
            "tanggal": "2026-12-12",
            "dibuat_oleh": "Petugas",
            "visual": {"deskripsi": "Teramati asap."},
            "klimatologi": {"deskripsi": "Cerah."},
            "gempa": {"deskripsi": ["1 kali gempa Hembusan."]},
            "rekomendasi": "Jangan mendekati kawah."
        },
        "share": {"url": "https://magma.esdm.go.id/v1/gunung-api/laporan/123"}
    }
    con.execute("""INSERT INTO var_report(noticenumber,code,tanggal,periode,jenis_laporan,dibuat_oleh,visual_json,klimatologi_json,gempa_json,rekomendasi,status_level,source_url,fetched_at,raw_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                ("202612120600", "SMR", "2026-12-12", None, None, "Petugas", json.dumps(report["laporan_terakhir"]["visual"]), json.dumps(report["laporan_terakhir"]["klimatologi"]), json.dumps(report["laporan_terakhir"]["gempa"]), "Jangan mendekati kawah.", 2, "https://example.test/api/v2/volcano/var/SMR", now, json.dumps(report)))
    con.execute("INSERT INTO ingest_run(job,mulai,selesai,status,jumlah,error,kursor_json) VALUES (?,?,?,?,?,?,?)",
                ("volcano_status", now, now, "ok", 1, None, None))
    con.commit()
    con.close()


def test_health_shape(tmp_path, monkeypatch):
    db = setup_db(tmp_path, monkeypatch)
    seed_minimal(db)
    client = TestClient(app)
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert "data" in body
    assert "stale" in body
    assert "kuota" in body["data"]


def test_volcano_status_endpoint(tmp_path, monkeypatch):
    db = setup_db(tmp_path, monkeypatch)
    seed_minimal(db)
    client = TestClient(app)
    r = client.get("/api/v1/volcanoes/SMR/status")
    assert r.status_code == 200
    body = r.json()
    assert body["data"]["status"] == "available"
    assert body["data"]["nama_level"] == "Waspada"
    assert body["sumber"]["url"].startswith("https://")


def test_reports_list_and_detail(tmp_path, monkeypatch):
    db = setup_db(tmp_path, monkeypatch)
    seed_minimal(db)
    client = TestClient(app)

    r = client.get("/api/v1/volcanoes/SMR/reports")
    assert r.status_code == 200
    body = r.json()
    assert body["data"]["total"] == 1
    assert body["data"]["items"][0]["noticenumber"] == "202612120600"

    r2 = client.get("/api/v1/reports/202612120600")
    assert r2.status_code == 200
    detail = r2.json()
    assert detail["data"]["kutipan"]["rekomendasi"] == "Jangan mendekati kawah."
    assert detail["stale"] is False


def test_invalid_date_returns_400(tmp_path, monkeypatch):
    db = setup_db(tmp_path, monkeypatch)
    seed_minimal(db)
    client = TestClient(app)
    r = client.get("/api/v1/volcanoes/SMR/reports?from=2026-99-99")
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "parameter_tidak_valid"
