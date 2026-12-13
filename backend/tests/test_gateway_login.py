"""Batas login MAGMA: 1 kali per jam, patuhi Retry-After, token dipakai ulang."""
from __future__ import annotations

import asyncio
import time

import httpx
import pytest

from app import config, gateway as gw


class FakeDb:
    def __init__(self) -> None:
        self.meta: dict[str, str] = {}
        self.token: dict | None = None
        self.responses: dict = {}

    def get_meta(self, key):
        return self.meta.get(key)

    def set_meta(self, key, value):
        self.meta[key] = value

    def load_token(self):
        return self.token

    def save_token(self, token, expired_at):
        self.token = {"token": token, "expired_at": expired_at, "obtained_at": time.time()}

    def clear_token(self):
        self.token = None

    def bump_daily_counter(self):
        return 1

    def latest_response(self, path, key):
        return self.responses.get((path, key))

    def save_response(self, path, key, raw, status):
        pass


class FakeClient:
    def __init__(self, login_responses, get_responses=None) -> None:
        self.login_responses = list(login_responses)
        self.get_responses = list(get_responses or [])
        self.login_calls = 0
        self.get_calls = 0

    async def post(self, url, **kwargs):
        self.login_calls += 1
        return self.login_responses.pop(0)

    async def get(self, url, **kwargs):
        self.get_calls += 1
        return self.get_responses.pop(0)


def _resp(status, json=None, headers=None):
    return httpx.Response(status, json=json, headers=headers or {}, request=httpx.Request("GET", "http://x"))


@pytest.fixture
def env(monkeypatch):
    fake = FakeDb()
    monkeypatch.setattr(gw, "db", fake)
    monkeypatch.setattr(config, "MAGMA_APP_ID", "id")
    monkeypatch.setattr(config, "MAGMA_SECRET_KEY", "secret")
    g = gw.MagmaGateway()

    def install(client):
        monkeypatch.setattr(g, "client", lambda: client)
        return client

    return g, fake, install


def run(coro):
    return asyncio.run(coro)


def test_token_dipakai_ulang_tanpa_login(env):
    g, fake, install = env
    client = install(FakeClient([_resp(200, {"token": "T1", "expired_at": "2999-01-01 00:00:00"})]))
    assert run(g._login()) == "T1"
    assert run(g._login()) == "T1"
    assert run(g._login()) == "T1"
    assert client.login_calls == 1


def test_expired_at_tidak_masuk_akal_tidak_memicu_login_ulang(env):
    g, fake, install = env
    # expired_at lebih awal daripada waktu token diterbitkan, seperti data MAGMA asli
    client = install(FakeClient([_resp(200, {"token": "T1", "expired_at": "2020-01-01 00:00:00"})]))
    for _ in range(5):
        assert run(g._login()) == "T1"
    assert client.login_calls == 1


def test_login_gagal_menahan_percobaan_berikutnya_sejam(env):
    g, fake, install = env
    client = install(FakeClient([_resp(403)]))
    with pytest.raises(gw.GatewayError) as first:
        run(g._login())
    assert first.value.error == "login_failed"
    for _ in range(10):
        with pytest.raises(gw.GatewayError) as again:
            run(g._login())
        assert again.value.error == "login_limited"
    assert client.login_calls == 1


def test_retry_after_dipatuhi(env):
    g, fake, install = env
    install(FakeClient([_resp(429, headers={"Retry-After": "7200"})]))
    with pytest.raises(gw.GatewayError):
        run(g._login())
    assert float(fake.meta["login_blocked_until"]) - time.time() > 7000
    assert g._login_wait() > 7000


def test_batas_tetap_berlaku_setelah_restart(env, monkeypatch):
    g, fake, install = env
    install(FakeClient([_resp(403)]))
    with pytest.raises(gw.GatewayError):
        run(g._login())
    baru = gw.MagmaGateway()  # proses baru, database sama
    client = FakeClient([_resp(200, {"token": "T", "expired_at": None})])
    monkeypatch.setattr(baru, "client", lambda: client)
    with pytest.raises(gw.GatewayError) as err:
        run(baru._login())
    assert err.value.error == "login_limited"
    assert client.login_calls == 0


def test_token_ditolak_server_tidak_langsung_login_dalam_sejam(env):
    g, fake, install = env
    client = install(
        FakeClient(
            [_resp(200, {"token": "T1", "expired_at": None})],
            [_resp(401)],
        )
    )
    assert run(g._login()) == "T1"
    with pytest.raises(gw.GatewayError) as err:
        run(g._login(force=True))
    assert err.value.error == "login_limited"
    assert client.login_calls == 1
    assert fake.token is None


def test_galat_login_memakai_cache_bila_ada(env):
    g, fake, install = env
    fake.responses[("/api/v2/volcano/list", "{}")] = {"data": [1, 2], "fetched_at": 123.0}
    install(FakeClient([_resp(403)]))
    hasil = run(g.fetch_json("/api/v2/volcano/list", ttl=0))
    assert hasil["data"] == [1, 2]
    assert hasil["is_stale"] is True
    assert hasil["fetched_at"] == 123.0


def test_galat_login_tanpa_cache_tetap_galat(env):
    g, fake, install = env
    install(FakeClient([_resp(403)]))
    with pytest.raises(gw.GatewayError):
        run(g.fetch_json("/api/v2/volcano/list", ttl=0))


def test_retry_after_format_tanggal_http():
    detik = gw._parse_retry_after("Wed, 21 Oct 2099 07:28:00 GMT")
    assert detik is not None and detik > 0
    assert gw._parse_retry_after("120") == 120.0
    assert gw._parse_retry_after("bukan angka") is None


def test_token_dari_env_dipakai_tanpa_login(env, monkeypatch):
    g, fake, install = env
    monkeypatch.setattr(config, "MAGMA_TOKEN", "TENV")
    monkeypatch.setattr(config, "MAGMA_TOKEN_EXPIRED_AT", "2020-01-01 00:00:00")
    client = install(FakeClient([]))
    assert run(g._login()) == "TENV"
    assert run(g._login()) == "TENV"
    assert client.login_calls == 0
    assert fake.token["token"] == "TENV"


def test_token_env_yang_ditolak_tidak_dipakai_lagi(env, monkeypatch):
    g, fake, install = env
    monkeypatch.setattr(config, "MAGMA_TOKEN", "TENV")
    client = install(FakeClient([_resp(200, {"token": "T2", "expired_at": "2999-01-01 00:00:00"})]))
    assert run(g._login()) == "TENV"
    # MAGMA menjawab 401: token dibuang, login biasa, dan token env tidak dipasang ulang.
    assert run(g._login(force=True)) == "T2"
    assert run(g._login()) == "T2"
    assert client.login_calls == 1
