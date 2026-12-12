"""Client MAGMA API untuk Lensa.

Aturan:
- Hanya modul ini yang memanggil MAGMA.
- Login maksimal 1 berhasil/jam, 3 gagal/jam (dijaga lokal).
- Token dipakai ulang sampai kedaluwarsa / 401.
- Rate limit 60/menit, 5000/hari; batas internal 4500.
- Cache mentah disimpan di SQLite.
- Kredensial hanya dari env; tidak ditulis ke log/exception.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

try:
    import fcntl
except Exception:  # pragma: no cover
    fcntl = None

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

UTC = timezone.utc
DEFAULT_BASE_URL = "https://vsi.esdm.go.id/data"  # verifikasi dengan probe.py
ALLOWED_PREFIXES = (
    "/api/login/stakeholder",
    "/api/v2/",
    "/api/public/",
)
PER_MINUTE = 40  # panduan tim: 40/menit
DAILY_LIMIT = 5000
DAILY_SOFT_LIMIT = 4500
MIN_GAP_S = 1.6
LOGIN_SUCCESS_WINDOW_S = 3600
LOGIN_FAIL_WINDOW_S = 3600
LOGIN_SUCCESS_MAX = 1
LOGIN_FAIL_MAX = 3


class MagmaError(RuntimeError):
    """Error aman (tanpa kredensial/URL rahasia)."""


class QuotaExceeded(MagmaError):
    pass


class LoginRateLimited(MagmaError):
    pass


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat()


def _json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def ensure_schema(con: sqlite3.Connection) -> None:
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS cache (
            cache_key TEXT PRIMARY KEY,
            endpoint TEXT NOT NULL,
            params_json TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            status_code INTEGER NOT NULL,
            body_json TEXT,
            source_url TEXT NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            status_code INTEGER,
            kind TEXT NOT NULL DEFAULT 'api'
        )
        """
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_calls_ts ON calls(ts)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_calls_kind_ts ON calls(kind, ts)")


def _quota_day_start(now: datetime | None = None) -> datetime:
    now = now or _utcnow()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def _window_start(seconds: int, now: datetime | None = None) -> datetime:
    return (now or _utcnow()) - timedelta(seconds=seconds)


@dataclass
class MagmaConfig:
    base_url: str = DEFAULT_BASE_URL
    app_id: str | None = None
    secret_key: str | None = None
    db_path: Path = Path("data/lensa.sqlite")
    token_path: Path = Path(".token.json")
    timeout_s: float = 60.0
    per_minute: int = PER_MINUTE
    daily_limit: int = DAILY_LIMIT
    daily_soft_limit: int = DAILY_SOFT_LIMIT

    @classmethod
    def from_env(cls, db_path: Path | str | None = None) -> "MagmaConfig":
        root = ROOT
        return cls(
            base_url=os.environ.get("MAGMA_URL", DEFAULT_BASE_URL).rstrip("/"),
            app_id=os.environ.get("MAGMA_APP_ID"),
            secret_key=os.environ.get("MAGMA_SECRET_KEY"),
            db_path=Path(db_path or os.environ.get("LENSA_DB_PATH", "data/lensa.sqlite")),
            token_path=Path(os.environ.get("LENSA_TOKEN_PATH", str(root / ".token.json"))),
        )


class MagmaClient:
    def __init__(self, config: MagmaConfig | None = None, client: httpx.Client | None = None):
        self.config = config or MagmaConfig.from_env()
        self.config.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(self.config.db_path)
        self.con.row_factory = sqlite3.Row
        ensure_schema(self.con)
        self.client = client or httpx.Client(base_url=self.config.base_url, timeout=self.config.timeout_s)
        self._token: str | None = None
        self._token_expired_at: str | None = None
        self._last_call = 0.0
        self._minute_calls: list[float] = []

    def close(self) -> None:
        self.client.close()
        self.con.close()

    def _source_url(self, endpoint: str) -> str:
        # URL sumber publik untuk metadata; jangan sertakan query rahasia.
        if endpoint.startswith("http"):
            return endpoint.split("?", 1)[0]
        return f"{self.config.base_url}{endpoint}"

    def _count_calls_since(self, start: datetime, kind: str | None = None) -> int:
        if kind is None:
            row = self.con.execute("SELECT COUNT(*) FROM calls WHERE ts >= ?", (_iso(start),)).fetchone()
        else:
            row = self.con.execute(
                "SELECT COUNT(*) FROM calls WHERE kind=? AND ts >= ?", (kind, _iso(start))
            ).fetchone()
        return int(row[0])

    def calls_today(self) -> int:
        return self._count_calls_since(_quota_day_start(), kind="api")

    def can_spend(self, n: int = 1) -> bool:
        return self.calls_today() + n <= self.config.daily_soft_limit

    def _throttle(self) -> None:
        now = time.monotonic()
        gap = MIN_GAP_S - (now - self._last_call)
        if gap > 0:
            time.sleep(gap)
        now = time.monotonic()
        self._minute_calls = [t for t in self._minute_calls if now - t < 60]
        if len(self._minute_calls) >= self.config.per_minute:
            time.sleep(60 - (now - self._minute_calls[0]) + 0.1)
        self._last_call = time.monotonic()
        self._minute_calls.append(self._last_call)

    def _log_call(self, endpoint: str, status_code: int | None, kind: str = "api") -> None:
        self.con.execute(
            "INSERT INTO calls(ts, endpoint, status_code, kind) VALUES (?,?,?,?)",
            (_iso(_utcnow()), endpoint, status_code, kind),
        )
        self.con.commit()

    def _cache_key(self, endpoint: str, params: dict[str, Any] | None) -> str:
        return endpoint + "\n" + _json_dumps(params or {})

    def _cache_get(self, endpoint: str, params: dict[str, Any] | None, max_age_s: float | None):
        row = self.con.execute(
            "SELECT status_code, body_json, fetched_at, source_url FROM cache WHERE cache_key=?",
            (self._cache_key(endpoint, params),),
        ).fetchone()
        if not row or int(row["status_code"]) != 200:
            return None
        fetched_at = datetime.fromisoformat(row["fetched_at"])
        age = (_utcnow() - fetched_at).total_seconds()
        if max_age_s is not None and age > max_age_s:
            return None
        return {
            "status_code": int(row["status_code"]),
            "body": json.loads(row["body_json"]) if row["body_json"] is not None else None,
            "fetched_at": row["fetched_at"],
            "source_url": row["source_url"],
            "age_s": max(0, int(age)),
        }

    def _cache_put(self, endpoint: str, params: dict[str, Any] | None, status_code: int, body: Any) -> None:
        self.con.execute(
            """
            INSERT OR REPLACE INTO cache(cache_key, endpoint, params_json, fetched_at, status_code, body_json, source_url)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                self._cache_key(endpoint, params),
                endpoint,
                _json_dumps(params or {}),
                _iso(_utcnow()),
                status_code,
                _json_dumps(body),
                self._source_url(endpoint),
            ),
        )
        self.con.commit()

    def _login_allowed(self, force: bool = False) -> None:
        now = _utcnow()
        ok = self._count_calls_since(_window_start(LOGIN_SUCCESS_WINDOW_S, now), kind="login_ok")
        fail = self._count_calls_since(_window_start(LOGIN_FAIL_WINDOW_S, now), kind="login_fail")
        # force=True dipakai saat token ditolak 401; tetap hormati batas gagal.
        if ok >= LOGIN_SUCCESS_MAX and not force:
            raise LoginRateLimited("Batas login berhasil per jam tercapai; pakai token yang ada.")
        if fail >= LOGIN_FAIL_MAX:
            raise LoginRateLimited("Batas login gagal per jam tercapai.")

    def _load_token_file(self) -> None:
        if self._token:
            return
        p = self.config.token_path
        if not p.exists():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return
        token = data.get("token")
        exp = str(data.get("expired_at") or "")
        if token:
            self._token = token
            self._token_expired_at = exp

    def _save_token_file(self) -> None:
        if not self._token:
            return
        p = self.config.token_path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"token": self._token, "expired_at": self._token_expired_at or ""}, ensure_ascii=False))

    def _clear_token_file(self) -> None:
        try:
            if self.config.token_path.exists():
                self.config.token_path.unlink()
        except Exception:
            pass

    def _token_is_valid(self) -> bool:
        self._load_token_file()
        if not self._token:
            return False
        if not self._token_expired_at:
            return True
        # expired_at dari API biasanya "YYYY-MM-DD HH:MM:SS" (00:00 UTC = 07:00 WIB).
        try:
            raw = self._token_expired_at.strip()
            if len(raw) == 10:
                return raw > _utcnow().date().isoformat()
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            return dt > _utcnow()
        except Exception:
            return True

    def _login_lock_path(self) -> Path:
        return self.config.token_path.with_suffix(self.config.token_path.suffix + ".lock")

    def login(self, force: bool = False) -> str:
        # 0) token manual via env (untuk hindari login saat window terkunci)
        env_token = os.environ.get("MAGMA_TOKEN")
        if env_token and not force:
            self._token = env_token.strip()
            self._token_expired_at = os.environ.get("MAGMA_TOKEN_EXPIRED_AT") or self._token_expired_at
            return self._token

        # 1) pakai token memory/file yang masih valid
        if not force and self._token_is_valid():
            return self._token  # type: ignore[return-value]

        # 2) kunci lintas-proses agar tidak login ganda
        lock_path = self._login_lock_path()
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with open(lock_path, "a+", encoding="utf-8") as lockf:
            if fcntl is not None:
                fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
            try:
                # cek ulang setelah dapat lock (proses lain mungkin sudah login)
                self._token = None
                self._token_expired_at = None
                if not force and self._token_is_valid():
                    return self._token  # type: ignore[return-value]

                if force:
                    self._token = None
                    self._token_expired_at = None
                    self._clear_token_file()

                self._login_allowed(force=force)
                app_id = self.config.app_id
                secret_key = self.config.secret_key
                if not app_id or not secret_key:
                    raise MagmaError("Kredensial MAGMA belum dikonfigurasi.")
                try:
                    r = self.client.post(
                        "/api/login/stakeholder",
                        params={"app_id": app_id, "secret_key": secret_key},
                    )
                except httpx.HTTPError as e:
                    self._log_call("/api/login/stakeholder", None, kind="login_fail")
                    raise MagmaError("Login MAGMA gagal karena gangguan jaringan.") from e

                if r.status_code == 200:
                    data = r.json()
                    token = data.get("token")
                    if not token:
                        self._log_call("/api/login/stakeholder", r.status_code, kind="login_fail")
                        raise MagmaError("Respons login MAGMA tidak valid.")
                    self._token = token
                    self._token_expired_at = str(data.get("expired_at") or "")
                    self._save_token_file()
                    self._log_call("/api/login/stakeholder", r.status_code, kind="login_ok")
                    return token

                self._log_call("/api/login/stakeholder", r.status_code, kind="login_fail")
                if r.status_code in (401, 403):
                    raise MagmaError("Login MAGMA ditolak.")
                if r.status_code == 429:
                    msg = ""
                    retry_after = r.headers.get("Retry-After")
                    try:
                        body = r.json()
                        if isinstance(body, dict):
                            msg = str(body.get("message") or "")
                    except Exception:
                        msg = ""
                    # Jika server bilang pakai token existing, coba baca token file lagi.
                    self._token = None
                    self._token_expired_at = None
                    if self._token_is_valid():
                        return self._token  # type: ignore[return-value]
                    if "reuse" in msg.lower() or "existing token" in msg.lower():
                        raise LoginRateLimited("Login MAGMA dibatasi: gunakan token yang sudah ada (tunggu window login).")
                    if retry_after:
                        raise LoginRateLimited(f"Login MAGMA dibatasi; Retry-After={retry_after} detik.")
                    raise LoginRateLimited("Login MAGMA dibatasi; coba lagi nanti.")
                raise MagmaError(f"Login MAGMA gagal (HTTP {r.status_code}).")
            finally:
                if fcntl is not None:
                    fcntl.flock(lockf.fileno(), fcntl.LOCK_UN)

    def get(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        *,
        auth: bool = True,
        use_cache: bool = True,
        max_age_s: float | None = None,
        allow_stale_on_error: bool = True,
    ) -> dict[str, Any]:
        if not endpoint.startswith(ALLOWED_PREFIXES):
            raise MagmaError("Endpoint tidak diizinkan.")
        cached = self._cache_get(endpoint, params, max_age_s) if use_cache else None
        if cached is not None:
            return {**cached, "from_cache": True}

        if not self.can_spend(1):
            stale = self._cache_get(endpoint, params, None) if allow_stale_on_error else None
            if stale:
                return {**stale, "from_cache": True, "quota_blocked": True}
            raise QuotaExceeded("Batas internal kuota harian tercapai.")

        self._throttle()
        headers = {}
        if auth:
            headers["Authorization"] = f"Bearer {self.login()}"
        try:
            r = self.client.get(endpoint, params=params, headers=headers)
        except httpx.HTTPError as e:
            self._log_call(endpoint, None, kind="api")
            stale = self._cache_get(endpoint, params, None) if allow_stale_on_error else None
            if stale:
                return {**stale, "from_cache": True, "network_error": True}
            raise MagmaError("Panggilan MAGMA gagal karena gangguan jaringan.") from e

        # Satu kali relogin saat 401.
        if auth and r.status_code == 401:
            self._token = None
            self._token_expired_at = None
            self._clear_token_file()
            headers["Authorization"] = f"Bearer {self.login(force=True)}"
            self._throttle()
            r = self.client.get(endpoint, params=params, headers=headers)

        self._log_call(endpoint, r.status_code, kind="api")

        if r.status_code == 429:
            stale = self._cache_get(endpoint, params, None) if allow_stale_on_error else None
            if stale:
                return {**stale, "from_cache": True, "rate_limited": True}
            raise QuotaExceeded("MAGMA API membatasi permintaan.")

        body: Any
        try:
            body = r.json()
        except ValueError:
            body = {"raw_text": r.text}

        if r.status_code == 200:
            self._cache_put(endpoint, params, r.status_code, body)
            return {
                "status_code": 200,
                "body": body,
                "fetched_at": _iso(_utcnow()),
                "source_url": self._source_url(endpoint),
                "age_s": 0,
                "from_cache": False,
            }

        stale = self._cache_get(endpoint, params, None) if allow_stale_on_error else None
        if stale:
            return {**stale, "from_cache": True, "upstream_status": r.status_code}
        raise MagmaError(f"Panggilan MAGMA gagal (HTTP {r.status_code}).")
