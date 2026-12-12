import json
import sqlite3
from pathlib import Path

import httpx

from lensa.magma_client import MagmaClient, MagmaConfig


def make_client(tmp_path: Path, handler):
    transport = httpx.MockTransport(handler)
    config = MagmaConfig(
        base_url="https://example.test",
        app_id="app",
        secret_key="secret",
        db_path=tmp_path / "test.sqlite",
        token_path=tmp_path / ".token.json",
    )
    http = httpx.Client(transport=transport, base_url=config.base_url)
    return MagmaClient(config=config, client=http)


def test_login_reuses_token(tmp_path):
    calls = {"login": 0}

    def handler(request: httpx.Request):
        if request.url.path == "/api/login/stakeholder":
            calls["login"] += 1
            return httpx.Response(200, json={"token": "tok-1", "expired_at": "2099-01-01"})
        if request.url.path == "/api/v2/volcano/list":
            assert request.headers.get("Authorization") == "Bearer tok-1"
            return httpx.Response(200, json=[{"ga_code": "SMR", "ga_nama_gapi": "Semeru"}])
        return httpx.Response(404)

    client = make_client(tmp_path, handler)
    try:
        r1 = client.get("/api/v2/volcano/list")
        r2 = client.get("/api/v2/volcano/list")
        assert r1["status_code"] == 200
        assert r2["from_cache"] is True
        assert calls["login"] == 1
    finally:
        client.close()


def test_relogin_on_401(tmp_path):
    calls = {"login": 0, "data": 0}

    def handler(request: httpx.Request):
        if request.url.path == "/api/login/stakeholder":
            calls["login"] += 1
            return httpx.Response(200, json={"token": f"tok-{calls['login']}", "expired_at": "2099-01-01"})
        if request.url.path == "/api/v2/volcano/list":
            calls["data"] += 1
            if calls["data"] == 1:
                return httpx.Response(401, json={"message": "unauthorized"})
            return httpx.Response(200, json=[])
        return httpx.Response(404)

    client = make_client(tmp_path, handler)
    try:
        r = client.get("/api/v2/volcano/list", use_cache=False)
        assert r["status_code"] == 200
        assert calls["login"] == 2
        assert calls["data"] == 2
    finally:
        client.close()


def test_daily_limit_blocks_after_soft_limit(tmp_path):
    def handler(request: httpx.Request):
        if request.url.path == "/api/login/stakeholder":
            return httpx.Response(200, json={"token": "tok", "expired_at": "2099-01-01"})
        if request.url.path == "/api/v2/volcano/list":
            return httpx.Response(200, json=[])
        return httpx.Response(404)

    client = make_client(tmp_path, handler)
    try:
        # isi calls sampai soft limit
        con = sqlite3.connect(tmp_path / "test.sqlite")
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).replace(hour=0, minute=5, second=0, microsecond=0).isoformat()
        con.executemany(
            "INSERT INTO calls(ts, endpoint, status_code, kind) VALUES (?,?,?,?)",
            [(now, "/api/v2/x", 200, "api") for _ in range(4500)],
        )
        con.commit()
        con.close()

        try:
            client.get("/api/v2/volcano/list", use_cache=False)
            assert False, "harusnya kena limit"
        except Exception as e:
            assert "kuota" in str(e).lower() or "batas" in str(e).lower()
    finally:
        client.close()


def test_error_does_not_leak_secret(tmp_path):
    def handler(request: httpx.Request):
        if request.url.path == "/api/login/stakeholder":
            return httpx.Response(500, json={"message": "boom"})
        return httpx.Response(404)

    client = make_client(tmp_path, handler)
    try:
        try:
            client.login(force=True)
            assert False, "harus gagal"
        except Exception as e:
            msg = str(e)
            assert "secret" not in msg.lower()
            assert "app" not in msg.lower() or "MAGMA" in msg
    finally:
        client.close()
