from fastapi.testclient import TestClient

from app.config import SCHEDULER_ENABLED
from app.main import app
from app.scheduler import scheduler


def test_scheduler_disabled_by_default():
    assert SCHEDULER_ENABLED is False
    status = scheduler.status()
    assert status["enabled"] is False
    assert status["berjalan"] is False


def test_health_includes_scheduler_and_kata_terlarang_endpoint():
    with TestClient(app) as client:
        health = client.get("/api/health").json()
        assert health["ok"] is True
        assert "scheduler" in health
        assert health["scheduler"]["berjalan"] is False

        report = client.get("/api/kata-terlarang").json()
        assert report["data"]["bersih"] is True, report["data"]["hasil"]
        assert report["data"]["total"] == 0
        assert report["meta"]["turunan"] is True
        assert report["meta"]["sumber"] == "MAGMA Indonesia, PVMBG"
