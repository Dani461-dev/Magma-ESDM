"""Gerbang minimal ke MAGMA API: token dipakai ulang, pembatas laju, cache SQLite.

Semua respons disimpan ke tabel raw_response (source_endpoint, params, fetched_at,
status_code, raw_json). Modul analisis hanya membaca dari database.
Catatan: ini versi sementara untuk pekerjaan peran B; peran A boleh menggantinya
asal skema tabel raw_response dipertahankan.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BASE = "https://vsi.esdm.go.id/data"
TOKEN_FILE = ROOT / ".token.json"
DB_PATH = ROOT / "data" / "snapshot.sqlite"
ALLOWED_PREFIXES = (
    "/api/v2/volcano/", "/api/v2/ground-movement", "/api/v2/area/",
    "/api/v2/earthquake-tsunami", "/api/v2/geohazard-dashboard/",
    "/api/v2/home/esdm", "/api/v2/press-release",
    "/api/public/cap/", "/api/public/geohazard/",
)
PER_MINUTE = 40
MIN_GAP_S = 1.6
DAILY_SOFT_LIMIT = 4500
WIB = timezone(timedelta(hours=7))


class QuotaError(RuntimeError):
    pass


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("""CREATE TABLE IF NOT EXISTS raw_response (
        source_endpoint TEXT NOT NULL,
        params TEXT NOT NULL,
        fetched_at TEXT NOT NULL,
        status_code INTEGER NOT NULL,
        raw_json TEXT,
        PRIMARY KEY (source_endpoint, params))""")
    con.execute("""CREATE TABLE IF NOT EXISTS call_log (
        ts TEXT NOT NULL, path TEXT NOT NULL, status_code INTEGER)""")
    return con


def _quota_day_start() -> datetime:
    """Kuota reset 00:00 UTC (07:00 WIB)."""
    now = datetime.now(timezone.utc)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


class Gateway:
    def __init__(self, db_path: Path = DB_PATH):
        self.con = connect(db_path)
        self.client = httpx.Client(base_url=BASE, timeout=60)
        self._token: str | None = None
        self._calls: list[float] = []
        self._last = 0.0

    # --- token ---
    def token(self) -> str:
        if self._token:
            return self._token
        if TOKEN_FILE.exists():
            cached = json.loads(TOKEN_FILE.read_text())
            # expired_at "YYYY-MM-DD 00:00:00" = 07:00 WIB hari itu
            if cached.get("expired_at", "")[:10] > date.today().isoformat():
                self._token = cached["token"]
                return self._token
        r = self.client.post("/api/login/stakeholder", params={
            "app_id": os.environ["MAGMA_APP_ID"],
            "secret_key": os.environ["MAGMA_SECRET_KEY"]})
        if r.status_code != 200:
            raise QuotaError(f"Login gagal HTTP {r.status_code}: {r.text[:200]}")
        data = r.json()
        TOKEN_FILE.write_text(json.dumps({"token": data["token"], "expired_at": data["expired_at"]}))
        self._token = data["token"]
        return self._token

    # --- kuota ---
    def calls_today(self) -> int:
        start = _quota_day_start().isoformat()
        return self.con.execute("SELECT COUNT(*) FROM call_log WHERE ts >= ?", (start,)).fetchone()[0]

    def _throttle(self):
        now = time.time()
        wait = MIN_GAP_S - (now - self._last)
        if wait > 0:
            time.sleep(wait)
        now = time.time()
        self._calls = [t for t in self._calls if now - t < 60]
        if len(self._calls) >= PER_MINUTE:
            time.sleep(60 - (now - self._calls[0]) + 0.5)
        self._last = time.time()
        self._calls.append(self._last)

    # --- panggilan ---
    def get(self, path: str, params: dict | None = None, *, auth: bool = True,
            use_cache: bool = True, max_age_s: float | None = None) -> tuple[int, object]:
        """max_age_s: umur maksimum cache (detik); None = cache tidak kedaluwarsa."""
        if not path.startswith(ALLOWED_PREFIXES):
            raise ValueError(f"Endpoint tidak diizinkan: {path}")
        pkey = json.dumps(params or {}, sort_keys=True)
        if use_cache:
            row = self.con.execute(
                "SELECT status_code, raw_json, fetched_at FROM raw_response "
                "WHERE source_endpoint=? AND params=?", (path, pkey)).fetchone()
            if row and row[0] == 200:
                umur = (datetime.now(timezone.utc) - datetime.fromisoformat(row[2])).total_seconds()
                if max_age_s is None or umur <= max_age_s:
                    return row[0], json.loads(row[1])
        if self.calls_today() >= DAILY_SOFT_LIMIT:
            raise QuotaError("Batas lunak kuota harian tercapai")
        self._throttle()
        headers = {"Authorization": f"Bearer {self.token()}"} if auth else {}
        r = self.client.get(path, params=params, headers=headers)
        ts = datetime.now(timezone.utc).isoformat()
        self.con.execute("INSERT INTO call_log VALUES (?,?,?)", (ts, path, r.status_code))
        if r.status_code == 429:
            self.con.commit()
            raise QuotaError(f"429 di {path}; Retry-After={r.headers.get('Retry-After')}")
        if r.status_code == 401:
            TOKEN_FILE.unlink(missing_ok=True)
            self.con.commit()
            raise QuotaError("401: token ditolak")
        try:
            body = r.json()
        except ValueError:
            body = r.text
        self.con.execute(
            "INSERT OR REPLACE INTO raw_response VALUES (?,?,?,?,?)",
            (path, pkey, ts, r.status_code, json.dumps(body, ensure_ascii=False)))
        self.con.commit()
        return r.status_code, body
