from datetime import datetime, timedelta, timezone

from lensa.app.db import connect
from lensa.app.services.status import get_official_status

UTC = timezone.utc


def seed_snapshot(db_path, *, fetched_at, level=2, nama_level="Waspada", code="SMR"):
    con = connect(db_path)
    con.execute("INSERT OR REPLACE INTO volcano(code, nama, updated_at) VALUES (?,?,?)", (code, "Semeru", fetched_at))
    con.execute(
        """INSERT INTO volcano_status_snapshot(code, level, nama_level, tanggal, source_url, fetched_at, raw_json, is_current)
           VALUES (?,?,?,?,?,?,?,1)""",
        (code, level, nama_level, "2026-12-12", "https://example.test/api/v2/volcano/list/status", fetched_at, "{}"),
    )
    con.commit()
    con.close()


def test_status_unavailable_when_stale(tmp_path, monkeypatch):
    db = tmp_path / "lensa.sqlite"
    old = (datetime.now(UTC) - timedelta(minutes=30)).isoformat()
    seed_snapshot(db, fetched_at=old)
    monkeypatch.setenv("LENSA_DB_PATH", str(db))
    # reload settings by passing db_path directly via function; service uses get_settings() but also accepts db_path
    res = get_official_status("SMR", now=datetime.now(UTC), db_path=str(db))
    assert res["data"]["status"] == "unavailable"
    assert res["stale"] is True


def test_status_available_when_fresh(tmp_path):
    db = tmp_path / "lensa.sqlite"
    fresh = (datetime.now(UTC) - timedelta(minutes=2)).isoformat()
    seed_snapshot(db, fetched_at=fresh, level=2, nama_level="Waspada")
    res = get_official_status("SMR", now=datetime.now(UTC), db_path=str(db))
    assert res["data"]["status"] == "available"
    assert res["data"]["level"] == 2
    assert res["data"]["nama_level"] == "Waspada"
    assert res["stale"] is False


def test_status_unavailable_when_no_data(tmp_path):
    db = tmp_path / "lensa.sqlite"
    connect(db).close()
    res = get_official_status("SMR", now=datetime.now(UTC), db_path=str(db))
    assert res["data"]["status"] == "unavailable"
    assert res["stale"] is True
