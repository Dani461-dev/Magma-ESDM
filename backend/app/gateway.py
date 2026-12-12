from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import time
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


class MagmaGateway:
    def __init__(self) -> None:
        config.apply_dns_override()
        self._client: httpx.AsyncClient | None = None
        self._minute_calls: list[float] = []
        self._throttle_lock = asyncio.Lock()
        self._login_lock = asyncio.Lock()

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
    async def _login(self, force: bool = False) -> str:
        async with self._login_lock:
            if not force:
                stored = db.load_token()
                if stored:
                    expired = _parse_expired_at(stored.get("expired_at"))
                    if expired is None or dt.datetime.now(dt.timezone.utc) < expired:
                        return stored["token"]

            if not config.MAGMA_APP_ID or not config.MAGMA_SECRET_KEY:
                raise GatewayError(
                    503,
                    "no_credentials",
                    "Kredensial MAGMA tidak tersedia di server.",
                )

            last_login = float(db.get_meta("last_login_at") or 0)
            if time.time() - last_login < config.LOGIN_MIN_INTERVAL and force:
                # Token was rejected, but we must respect the 1 login/hour rule.
                db.clear_token()
                raise GatewayError(
                    401,
                    "login_limited",
                    "Token ditolak dan batas login 1/jam belum lewat.",
                )

            await self.throttle()
            db.set_meta("last_login_attempt_at", str(time.time()))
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
                raise GatewayError(502, "login_failed", f"Gagal login: {exc}") from exc

            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "3600")
                raise GatewayError(
                    429,
                    "login_limited",
                    f"Batas login tercapai; coba lagi dalam {retry_after} detik.",
                )
            if response.status_code != 200:
                raise GatewayError(
                    502,
                    "login_failed",
                    f"Login MAGMA gagal (HTTP {response.status_code}).",
                )

            payload = response.json()
            token = payload.get("token")
            if not token:
                raise GatewayError(502, "login_failed", "Respons login tanpa token.")

            db.save_token(token, payload.get("expired_at"))
            db.set_meta("last_login_at", str(time.time()))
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
                db.clear_token()
                token = await self._login(force=True)
                response = await self.client().get(
                    path, params=clean, headers={"Authorization": f"Bearer {token}"}
                )
            response.raise_for_status()
            data = response.json()
            db.save_response(path, key, json.dumps(data), response.status_code)
            return {"data": data, "fetched_at": time.time(), "is_stale": False}
        except GatewayError:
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
                db.clear_token()
                token = await self._login(force=True)
                headers["Authorization"] = f"Bearer {token}"
                response = await self.client().get(path, params=clean, headers=headers)
            response.raise_for_status()
            text = response.text
            if cache:
                db.save_response(path, key, json.dumps(text), response.status_code)
            return {"text": text, "fetched_at": time.time(), "is_stale": False}
        except GatewayError:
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
        stored = db.load_token()
        expired = _parse_expired_at(stored.get("expired_at")) if stored else None
        return {
            "hasCredentials": bool(config.MAGMA_APP_ID and config.MAGMA_SECRET_KEY),
            "hasToken": bool(stored),
            "tokenExpiredAt": stored.get("expired_at") if stored else None,
            "tokenValid": bool(
                stored and (expired is None or dt.datetime.now(dt.timezone.utc) < expired)
            ),
            "lastLoginAt": db.get_meta("last_login_at"),
        }


gateway = MagmaGateway()
