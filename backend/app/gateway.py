from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import time
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

from . import config, db


class GatewayError(Exception):
    def __init__(self, status_code: int, error: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error = error
        self.message = message


def _parse_expired_at(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            parsed = dt.datetime.strptime(value, fmt)
            return parsed.replace(tzinfo=dt.timezone.utc)
        except ValueError:
            continue
    return None


def _meta_float(key: str) -> float:
    try:
        return float(db.get_meta(key) or 0)
    except ValueError:
        return 0.0


def _parse_retry_after(value: str | None) -> float | None:
    """Retry-After boleh berupa detik atau tanggal HTTP."""
    if not value:
        return None
    value = value.strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return max(0.0, when.timestamp() - time.time())


def _token_expired(stored: dict[str, Any]) -> bool:
    """Token dianggap kedaluwarsa hanya bila tanggalnya masuk akal.

    MAGMA pernah memberi expired_at yang lebih awal daripada waktu token itu
    diterbitkan. Tanggal seperti itu tidak dipercaya: token tetap dipakai sampai
    server menjawab 401, supaya tidak memicu login ulang di setiap permintaan.
    """
    expired = _parse_expired_at(stored.get("expired_at"))
    if expired is None:
        return False
    obtained = stored.get("obtained_at")
    if obtained and expired.timestamp() <= float(obtained):
        return False
    return dt.datetime.now(dt.timezone.utc) >= expired


# Galat yang boleh digantikan data cache (login ditahan, kuota habis, dsb.).
_CACHE_FALLBACK_ERRORS = frozenset(
    {"login_failed", "login_limited", "no_credentials", "quota_exceeded"}
)


class MagmaGateway:
    def __init__(self) -> None:
        config.apply_dns_override()
        self._client: httpx.AsyncClient | None = None
        self._minute_calls: list[float] = []
        self._throttle_lock = asyncio.Lock()
        self._login_lock = asyncio.Lock()
        self._token_env_ditolak = False
        self._token: dict[str, Any] | None = None

    # ------------------------------------------------------------------ client
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=config.MAGMA_BASE_URL,
                timeout=config.FETCH_TIMEOUT,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "LensaMAGMA/1.0 (hackathon; +https://magma.esdm.go.id)",
                },
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    # ---------------------------------------------------------------- allowlist
    @staticmethod
    def _allowed(key: str) -> bool:
        return any(key.startswith(prefix) for prefix in config.ALLOWED_PREFIXES)

    @staticmethod
    def _public_allowed(key: str) -> bool:
        return any(key.startswith(prefix) for prefix in config.PUBLIC_PREFIXES)

    # ------------------------------------------------------------------ throttle
    async def throttle(self) -> None:
        async with self._throttle_lock:
            while True:
                now = time.time()
                self._minute_calls = [t for t in self._minute_calls if now - t < 60]
                if len(self._minute_calls) < config.THROTTLE_PER_MINUTE:
                    self._minute_calls.append(time.time())
                    break
                wait = 60 - (now - self._minute_calls[0])
                await asyncio.sleep(max(0.5, wait))
        daily = db.bump_daily_counter()
        if daily > config.DAILY_LIMIT:
            raise GatewayError(
                429,
                "quota_exceeded",
                "Kuota harian internal tercapai; menggunakan data cache.",
            )

    # --------------------------------------------------------------------- auth
    def _stored_token(self) -> dict[str, Any] | None:
        """Token di memori proses; jatuh ke database hanya saat memori kosong."""
        if self._token is None:
            self._token = db.load_token()
        if self._token is None and config.MAGMA_TOKEN and not self._token_env_ditolak:
            # Server baru: mulai dari token yang diberikan lewat env, tanpa memakai jatah login.
            db.save_token(config.MAGMA_TOKEN, config.MAGMA_TOKEN_EXPIRED_AT)
            self._token = db.load_token()
        return self._token

    def _forget_token(self) -> None:
        self._token = None
        self._token_env_ditolak = True  # token env yang ditolak server tidak dipakai lagi
        db.clear_token()

    def _login_wait(self) -> float:
        """Sisa detik sebelum login baru boleh dicoba (maksimal 1 kali per jam)."""
        until = _meta_float("login_blocked_until")
        for key in ("last_login_attempt_at", "last_login_at"):
            until = max(until, _meta_float(key) + config.LOGIN_MIN_INTERVAL)
        return max(0.0, until - time.time())

    async def _login(self, force: bool = False) -> str:
        async with self._login_lock:
            stored = self._stored_token()
            if stored and not force and not _token_expired(stored):
                return stored["token"]
            if force:
                self._forget_token()  # token ini sudah ditolak server

            if not config.MAGMA_APP_ID or not config.MAGMA_SECRET_KEY:
                raise GatewayError(
                    503,
                    "no_credentials",
                    "Kredensial MAGMA tidak tersedia di server.",
                )

            wait = self._login_wait()
            if wait > 0:
                raise GatewayError(
                    429,
                    "login_limited",
                    f"Login MAGMA dibatasi 1 kali per jam; coba lagi dalam {int(wait) + 1} detik.",
                )

            await self.throttle()
            try:
                response = await self.client().post(
                    "/api/login/stakeholder",
                    params={
                        "app_id": config.MAGMA_APP_ID,
                        "secret_key": config.MAGMA_SECRET_KEY,
                    },
                    headers={"Accept": "application/json"},
                )
            except httpx.HTTPError as exc:
                # Permintaan tidak sampai ke server: tunggu sebentar, bukan sejam.
                db.set_meta("login_blocked_until", str(time.time() + 60))
                raise GatewayError(502, "login_failed", f"Gagal login: {exc}") from exc

            db.set_meta("last_login_attempt_at", str(time.time()))

            if response.status_code != 200:
                retry = _parse_retry_after(response.headers.get("Retry-After"))
                default = config.LOGIN_MIN_INTERVAL if response.status_code in (403, 429) else 300
                seconds = min(max(retry if retry is not None else default, 1.0), 86400.0)
                db.set_meta("login_blocked_until", str(time.time() + seconds))
                limited = response.status_code in (403, 429)
                raise GatewayError(
                    429 if response.status_code == 429 else 502,
                    "login_limited" if response.status_code == 429 else "login_failed",
                    f"Login MAGMA gagal (HTTP {response.status_code})"
                    + (f"; login berikutnya dicoba setelah {int(seconds)} detik." if limited else "."),
                )

            try:
                payload = response.json()
            except ValueError:
                payload = {}
            token = payload.get("token") if isinstance(payload, dict) else None
            if not token:
                db.set_meta("login_blocked_until", str(time.time() + 300))
                raise GatewayError(502, "login_failed", "Respons login tanpa token.")

            db.save_token(token, payload.get("expired_at"))
            self._token = db.load_token()
            db.set_meta("last_login_at", str(time.time()))
            db.set_meta("login_blocked_until", "0")
            db.set_meta("token_expired_at", str(payload.get("expired_at") or ""))
            return token

    # --------------------------------------------------------------------- core
    async def fetch_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        ttl: int = 60,
        *,
        allow_stale: bool = True,
    ) -> dict[str, Any]:
        if not self._allowed(path):
            raise GatewayError(403, "blocked_path", f"Endpoint tidak diizinkan: {path}")

        clean = {k: str(v) for k, v in (params or {}).items() if v not in (None, "")}
        key = json.dumps(clean, sort_keys=True)
        cached = db.latest_response(path, key)
        now = time.time()
        if cached and ttl >= 0 and now - cached["fetched_at"] <= ttl:
            return {
                "data": cached["data"],
                "fetched_at": cached["fetched_at"],
                "is_stale": False,
            }

        try:
            token = await self._login()
            await self.throttle()
            response = await self.client().get(
                path, params=clean, headers={"Authorization": f"Bearer {token}"}
            )
            if response.status_code == 429:
                retry = int(response.headers.get("Retry-After", "60") or 60)
                await asyncio.sleep(min(max(retry, 1), 60))
                response = await self.client().get(
                    path, params=clean, headers={"Authorization": f"Bearer {token}"}
                )
            if response.status_code == 401:
                token = await self._login(force=True)
                response = await self.client().get(
                    path, params=clean, headers={"Authorization": f"Bearer {token}"}
                )
            response.raise_for_status()
            data = response.json()
            db.save_response(path, key, json.dumps(data), response.status_code)
            return {"data": data, "fetched_at": time.time(), "is_stale": False}
        except GatewayError as exc:
            if allow_stale and cached and exc.error in _CACHE_FALLBACK_ERRORS:
                return {
                    "data": cached["data"],
                    "fetched_at": cached["fetched_at"],
                    "is_stale": True,
                    "error": exc.message,
                }
            raise
        except Exception as exc:  # noqa: BLE001 - fall back to cache on any error
            if allow_stale and cached:
                return {
                    "data": cached["data"],
                    "fetched_at": cached["fetched_at"],
                    "is_stale": True,
                    "error": str(exc),
                }
            raise GatewayError(502, "upstream_error", f"Gagal mengambil data: {exc}") from exc

    async def fetch_text(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        ttl: int = 30,
        *,
        accept: str = "*/*",
        public: bool = False,
        cache: bool = True,
    ) -> dict[str, Any]:
        """cache=False: jangan baca/tulis tabel responses (dipakai untuk koordinat pengguna)."""
        if public:
            if not self._public_allowed(path):
                raise GatewayError(403, "blocked_path", f"Endpoint tidak diizinkan: {path}")
        elif not self._allowed(path):
            raise GatewayError(403, "blocked_path", f"Endpoint tidak diizinkan: {path}")

        clean = {k: str(v) for k, v in (params or {}).items() if v not in (None, "")}
        key = ("public:" if public else "") + json.dumps(clean, sort_keys=True)
        cached = db.latest_response(path, key) if cache else None
        now = time.time()
        if cached and ttl >= 0 and now - cached["fetched_at"] <= ttl:
            return {
                "text": cached["data"],
                "fetched_at": cached["fetched_at"],
                "is_stale": False,
            }

        try:
            await self.throttle()
            headers = {"Accept": accept}
            if not public:
                token = await self._login()
                headers["Authorization"] = f"Bearer {token}"
            response = await self.client().get(path, params=clean, headers=headers)
            if not public and response.status_code == 401:
                token = await self._login(force=True)
                headers["Authorization"] = f"Bearer {token}"
                response = await self.client().get(path, params=clean, headers=headers)
            response.raise_for_status()
            text = response.text
            if cache:
                db.save_response(path, key, json.dumps(text), response.status_code)
            return {"text": text, "fetched_at": time.time(), "is_stale": False}
        except GatewayError as exc:
            if cached and exc.error in _CACHE_FALLBACK_ERRORS:
                return {
                    "text": cached["data"],
                    "fetched_at": cached["fetched_at"],
                    "is_stale": True,
                    "error": exc.message,
                }
            raise
        except Exception as exc:  # noqa: BLE001
            if cached:
                return {
                    "text": cached["data"],
                    "fetched_at": cached["fetched_at"],
                    "is_stale": True,
                    "error": str(exc),
                }
            raise GatewayError(502, "upstream_error", f"Gagal mengambil data: {exc}") from exc

    async def fetch_public_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        ttl: int = 3600,
    ) -> dict[str, Any]:
        result = await self.fetch_text(
            path, params, ttl=ttl, accept="application/json", public=True
        )
        try:
            data = json.loads(result["text"])
        except (TypeError, ValueError) as exc:
            raise GatewayError(502, "bad_upstream", "Respons publik bukan JSON.") from exc
        return {
            "data": data,
            "fetched_at": result["fetched_at"],
            "is_stale": result["is_stale"],
        }

    async def request_public_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        *,
        accept: str = "application/json",
    ) -> dict[str, Any]:
        """Public GET without persisting the (potentially huge) raw body.

        Used for WMS GetFeatureInfo, which may return hundreds of KB of
        geometry per point; only the extracted attributes are cached.
        """
        if not self._public_allowed(path):
            raise GatewayError(403, "blocked_path", f"Endpoint tidak diizinkan: {path}")
        clean = {k: str(v) for k, v in (params or {}).items() if v not in (None, "")}
        await self.throttle()
        try:
            response = await self.client().get(
                path, params=clean, headers={"Accept": accept}
            )
            response.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            raise GatewayError(502, "upstream_error", f"Gagal mengambil data: {exc}") from exc
        try:
            data = response.json()
        except ValueError as exc:
            raise GatewayError(502, "bad_upstream", "Respons bukan JSON.") from exc
        return {"data": data, "fetched_at": time.time(), "is_stale": False}

    # ---------------------------------------------------------------------- WMS
    async def fetch_wms(self, params: dict[str, str]) -> dict[str, Any]:
        request_type = (params.get("request") or "").lower()
        if request_type not in ("getmap", "getfeatureinfo", "getlegendgraphic"):
            raise GatewayError(400, "invalid_wms_request", "Request WMS tidak diizinkan.")

        layer_values: list[str] = []
        for name in ("layer", "layers", "query_layers"):
            raw = params.get(name)
            if raw:
                layer_values.extend([part.strip() for part in raw.split(",")])
        if not layer_values:
            raise GatewayError(400, "invalid_wms_layer", "Parameter layer wajib diisi.")
        for layer in layer_values:
            if not layer.startswith("pmbgi:"):
                raise GatewayError(
                    400, "invalid_wms_layer", "Layer harus memakai workspace pmbgi:."
                )

        def _int_param(name: str, maximum: int) -> None:
            if name in params and params[name]:
                try:
                    value = int(params[name])
                except ValueError as exc:
                    raise GatewayError(400, "invalid_wms_param", f"{name} tidak valid.") from exc
                if value <= 0 or value > maximum:
                    raise GatewayError(400, "invalid_wms_param", f"{name} di luar batas.")

        _int_param("width", 2048)
        _int_param("height", 2048)
        if request_type == "getfeatureinfo":
            _int_param("x", 4096)
            _int_param("y", 4096)
        if "bbox" in params:
            bbox_parts = [p for p in params["bbox"].split(",") if p.strip()]
            if len(bbox_parts) != 4:
                raise GatewayError(400, "invalid_wms_param", "bbox harus 4 nilai.")

        allowed_keys = {
            "service",
            "version",
            "request",
            "layer",
            "layers",
            "styles",
            "srs",
            "crs",
            "bbox",
            "width",
            "height",
            "format",
            "transparent",
            "query_layers",
            "x",
            "y",
            "info_format",
            "feature_count",
            "exceptions",
            "legend_options",
        }
        clean = {k: v for k, v in params.items() if k in allowed_keys and v != ""}
        canonical = json.dumps(clean, sort_keys=True)
        digest = hashlib.sha256(canonical.encode()).hexdigest()
        blob_path = config.WMS_CACHE_DIR / f"{digest}.bin"
        meta_path = config.WMS_CACHE_DIR / f"{digest}.json"

        if blob_path.exists() and meta_path.exists():
            meta = json.loads(meta_path.read_text())
            if time.time() - meta.get("fetched_at", 0) <= config.WMS_CACHE_TTL:
                return {
                    "content": blob_path.read_bytes(),
                    "content_type": meta.get("content_type", "application/octet-stream"),
                    "fetched_at": meta.get("fetched_at", 0),
                    "is_stale": False,
                }

        await self.throttle()
        try:
            response = await self.client().get(
                "/api/public/geohazard/map-layer/wms", params=clean
            )
            response.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            if blob_path.exists() and meta_path.exists():
                meta = json.loads(meta_path.read_text())
                return {
                    "content": blob_path.read_bytes(),
                    "content_type": meta.get("content_type", "application/octet-stream"),
                    "fetched_at": meta.get("fetched_at", 0),
                    "is_stale": True,
                    "error": str(exc),
                }
            raise GatewayError(502, "wms_error", f"Gagal mengambil WMS: {exc}") from exc

        content_type = response.headers.get("content-type", "application/octet-stream")
        blob_path.write_bytes(response.content)
        meta_path.write_text(
            json.dumps({"content_type": content_type, "fetched_at": time.time()})
        )
        return {
            "content": response.content,
            "content_type": content_type,
            "fetched_at": time.time(),
            "is_stale": False,
        }

    def token_status(self) -> dict[str, Any]:
        stored = self._stored_token()
        return {
            "hasCredentials": bool(config.MAGMA_APP_ID and config.MAGMA_SECRET_KEY),
            "hasToken": bool(stored),
            "tokenExpiredAt": stored.get("expired_at") if stored else None,
            "tokenValid": bool(stored and not _token_expired(stored)),
            "lastLoginAt": db.get_meta("last_login_at"),
            "loginBoleh": self._login_wait() <= 0,
            "loginMenitLagi": int(self._login_wait() // 60) + (1 if self._login_wait() % 60 else 0),
        }


gateway = MagmaGateway()
