from __future__ import annotations

import datetime as dt
import json
import sqlite3
import threading
import time
from typing import Any

from . import config

_lock = threading.Lock()
_conn: sqlite3.Connection | None = None


def _connection() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _init(_conn)
    return _conn


def _init(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            endpoint TEXT NOT NULL,
            params TEXT NOT NULL,
            fetched_at REAL NOT NULL,
            status INTEGER,
            raw TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_responses
            ON responses(endpoint, params, fetched_at);
        CREATE TABLE IF NOT EXISTS token (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            token TEXT NOT NULL,
            expired_at TEXT,
            obtained_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );

        -- v3.5 normalized domain tables (Role A storage; logic from Role B)
        CREATE TABLE IF NOT EXISTS rekomendasi_versi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode TEXT NOT NULL,
            noticenumber TEXT,
            tanggal TEXT,
            teks TEXT NOT NULL,
            normalized TEXT,
            hash TEXT NOT NULL,
            fields_json TEXT,
            fetched_at REAL,
            UNIQUE(kode, hash)
        );
        CREATE TABLE IF NOT EXISTS rekomendasi_field (
            versi_id INTEGER NOT NULL,
            field TEXT NOT NULL,
            value_json TEXT,
            confidence REAL,
            PRIMARY KEY (versi_id, field)
        );
        CREATE TABLE IF NOT EXISTS kajian (
            id TEXT PRIMARY KEY,
            judul TEXT,
            local_datetime TEXT,
            iso_datetime TEXT,
            tanggal TEXT,
            lat REAL,
            lon REAL,
            provinsi TEXT,
            kabupaten TEXT,
            kecamatan TEXT,
            deskripsi TEXT,
            kerentanan TEXT,
            rekomendasi TEXT,
            url TEXT,
            is_relokasi INTEGER DEFAULT 0,
            raw TEXT,
            fetched_at REAL
        );
        CREATE INDEX IF NOT EXISTS idx_kajian_pos ON kajian(lat, lon);
        CREATE TABLE IF NOT EXISTS desa (
            kode TEXT PRIMARY KEY,
            nama TEXT,
            provinsi TEXT,
            kabupaten TEXT,
            kecamatan TEXT,
            lat REAL,
            lon REAL
        );
        CREATE INDEX IF NOT EXISTS idx_desa_nama ON desa(nama);
        CREATE TABLE IF NOT EXISTS fasilitas (
            id TEXT PRIMARY KEY,
            osm_id TEXT,
            jenis TEXT,
            nama TEXT,
            lat REAL,
            lon REAL,
            alamat TEXT,
            zona_layer TEXT,
            zona_attrs TEXT,
            zona_fetched_at REAL,
            sumber TEXT
        );
        CREATE TABLE IF NOT EXISTS area_cache (
            key TEXT PRIMARY KEY,
            layer TEXT,
            attrs TEXT,
            fetched_at REAL
        );
        CREATE TABLE IF NOT EXISTS kesesuaian (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            checked_at REAL,
            total INTEGER,
            matched INTEGER,
            detail TEXT
        );
        """
    )
    conn.commit()


def save_response(endpoint: str, params: str, raw: str, status: int = 200) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO responses(endpoint, params, fetched_at, status, raw) VALUES (?,?,?,?,?)",
            (endpoint, params, time.time(), status, raw),
        )
        conn.commit()


def latest_response(endpoint: str, params: str) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(
            "SELECT raw, fetched_at, status FROM responses "
            "WHERE endpoint = ? AND params = ? ORDER BY id DESC LIMIT 1",
            (endpoint, params),
        ).fetchone()
    if row is None:
        return None
    try:
        data = json.loads(row["raw"])
    except (TypeError, ValueError):
        return None
    return {"data": data, "fetched_at": row["fetched_at"], "status": row["status"]}


def find_cached_prefix(endpoint_prefix: str) -> dict[str, Any] | None:
    """Return the most recent raw response for any endpoint starting with prefix."""
    with _lock:
        row = _connection().execute(
            "SELECT endpoint, params, raw, fetched_at FROM responses "
            "WHERE endpoint LIKE ? ORDER BY id DESC LIMIT 1",
            (endpoint_prefix + "%",),
        ).fetchone()
    if row is None:
        return None
    try:
        data = json.loads(row["raw"])
    except (TypeError, ValueError):
        return None
    return {
        "endpoint": row["endpoint"],
        "params": row["params"],
        "data": data,
        "fetched_at": row["fetched_at"],
    }


def save_token(token: str, expired_at: str | None) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO token(id, token, expired_at, obtained_at) VALUES (1,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET token=excluded.token, "
            "expired_at=excluded.expired_at, obtained_at=excluded.obtained_at",
            (token, expired_at, time.time()),
        )
        conn.commit()


def load_token() -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(
            "SELECT token, expired_at, obtained_at FROM token WHERE id = 1"
        ).fetchone()
    if row is None:
        return None
    return {
        "token": row["token"],
        "expired_at": row["expired_at"],
        "obtained_at": row["obtained_at"],
    }


def clear_token() -> None:
    with _lock:
        conn = _connection()
        conn.execute("DELETE FROM token WHERE id = 1")
        conn.commit()


def get_meta(key: str) -> str | None:
    with _lock:
        row = _connection().execute(
            "SELECT value FROM meta WHERE key = ?", (key,)
        ).fetchone()
    return None if row is None else row["value"]


def set_meta(key: str, value: str) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO meta(key, value) VALUES (?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        conn.commit()


def count_response(endpoint_prefix: str) -> int:
    with _lock:
        row = _connection().execute(
            "SELECT COUNT(*) AS n FROM responses WHERE endpoint LIKE ?",
            (endpoint_prefix + "%",),
        ).fetchone()
    return int(row["n"]) if row else 0


def _today() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def _loads(value: str | None, fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return fallback


# --------------------------------------------------------------- rekomendasi
def upsert_rekomendasi(
    kode: str,
    noticenumber: str | None,
    tanggal: str | None,
    teks: str,
    normalized: str,
    hash_value: str,
    fields: dict[str, Any],
    fetched_at: float | None = None,
) -> int:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO rekomendasi_versi"
            "(kode, noticenumber, tanggal, teks, normalized, hash, fields_json, fetched_at) "
            "VALUES (?,?,?,?,?,?,?,?) "
            "ON CONFLICT(kode, hash) DO UPDATE SET "
            "noticenumber=excluded.noticenumber, tanggal=excluded.tanggal, "
            "teks=excluded.teks, fields_json=excluded.fields_json, "
            "fetched_at=excluded.fetched_at",
            (
                kode,
                noticenumber,
                tanggal,
                teks,
                normalized,
                hash_value,
                json.dumps(fields, ensure_ascii=False),
                fetched_at or time.time(),
            ),
        )
        row = conn.execute(
            "SELECT id FROM rekomendasi_versi WHERE kode = ? AND hash = ?",
            (kode, hash_value),
        ).fetchone()
        versi_id = int(row["id"])
        for field, value in fields.items():
            conn.execute(
                "INSERT INTO rekomendasi_field(versi_id, field, value_json) VALUES (?,?,?) "
                "ON CONFLICT(versi_id, field) DO UPDATE SET value_json=excluded.value_json",
                (versi_id, field, json.dumps(value, ensure_ascii=False)),
            )
        conn.commit()
    return versi_id


def all_rekomendasi_versi() -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute(
            "SELECT id, kode, noticenumber, tanggal, teks, normalized, hash, "
            "fields_json, fetched_at FROM rekomendasi_versi "
            "ORDER BY kode ASC, tanggal ASC, noticenumber ASC"
        ).fetchall()
    return [
        {
            "id": row["id"],
            "kode": row["kode"],
            "noticenumber": row["noticenumber"],
            "tanggal": row["tanggal"],
            "teks": row["teks"],
            "normalized": row["normalized"],
            "hash": row["hash"],
            "fields": _loads(row["fields_json"], {}),
            "fetched_at": row["fetched_at"],
        }
        for row in rows
    ]


def list_rekomendasi_versi(kode: str) -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute(
            "SELECT id, kode, noticenumber, tanggal, teks, normalized, hash, "
            "fields_json, fetched_at FROM rekomendasi_versi WHERE kode = ? "
            "ORDER BY tanggal ASC, noticenumber ASC",
            (kode,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "kode": row["kode"],
            "noticenumber": row["noticenumber"],
            "tanggal": row["tanggal"],
            "teks": row["teks"],
            "normalized": row["normalized"],
            "hash": row["hash"],
            "fields": _loads(row["fields_json"], {}),
            "fetched_at": row["fetched_at"],
        }
        for row in rows
    ]


# --------------------------------------------------------------------- kajian
def upsert_kajian(item: dict[str, Any], fetched_at: float | None = None) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO kajian"
            "(id, judul, local_datetime, iso_datetime, tanggal, lat, lon, provinsi, "
            "kabupaten, kecamatan, deskripsi, kerentanan, rekomendasi, url, "
            "is_relokasi, raw, fetched_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET "
            "judul=excluded.judul, local_datetime=excluded.local_datetime, "
            "iso_datetime=excluded.iso_datetime, tanggal=excluded.tanggal, "
            "lat=excluded.lat, lon=excluded.lon, provinsi=excluded.provinsi, "
            "kabupaten=excluded.kabupaten, kecamatan=excluded.kecamatan, "
            "deskripsi=excluded.deskripsi, kerentanan=excluded.kerentanan, "
            "rekomendasi=excluded.rekomendasi, url=excluded.url, "
            "is_relokasi=excluded.is_relokasi, raw=excluded.raw, "
            "fetched_at=excluded.fetched_at",
            (
                item.get("id"),
                item.get("judul"),
                item.get("local_datetime"),
                item.get("iso_datetime"),
                item.get("tanggal"),
                item.get("lat"),
                item.get("lon"),
                item.get("provinsi"),
                item.get("kabupaten"),
                item.get("kecamatan"),
                item.get("deskripsi"),
                item.get("kerentanan"),
                item.get("rekomendasi"),
                item.get("url"),
                1 if item.get("is_relokasi") else 0,
                json.dumps(item.get("raw"), ensure_ascii=False),
                fetched_at or time.time(),
            ),
        )
        conn.commit()


def list_kajian() -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute("SELECT * FROM kajian ORDER BY local_datetime DESC").fetchall()
    return [dict(row) for row in rows]


def get_kajian(kajian_id: str) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute("SELECT * FROM kajian WHERE id = ?", (kajian_id,)).fetchone()
    return dict(row) if row else None


def count_kajian() -> int:
    with _lock:
        row = _connection().execute("SELECT COUNT(*) AS n FROM kajian").fetchone()
    return int(row["n"]) if row else 0


# ----------------------------------------------------------------------- desa
def upsert_desa(rows: list[dict[str, Any]]) -> int:
    count = 0
    with _lock:
        conn = _connection()
        for row in rows:
            kode = str(row.get("kode") or row.get("id") or "").strip()
            if not kode:
                continue
            conn.execute(
                "INSERT INTO desa(kode, nama, provinsi, kabupaten, kecamatan, lat, lon) "
                "VALUES (?,?,?,?,?,?,?) ON CONFLICT(kode) DO UPDATE SET "
                "nama=excluded.nama, provinsi=excluded.provinsi, kabupaten=excluded.kabupaten, "
                "kecamatan=excluded.kecamatan, lat=excluded.lat, lon=excluded.lon",
                (
                    kode,
                    row.get("nama"),
                    row.get("provinsi"),
                    row.get("kabupaten"),
                    row.get("kecamatan"),
                    row.get("lat"),
                    row.get("lon"),
                ),
            )
            count += 1
        conn.commit()
    return count


def search_desa(query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Semua kata harus muncul di nama desa, kecamatan, atau kabupaten ("kota kulon garut").

    Nama desa yang diawali kueri tampil dulu, lalu desa yang punya titik acuan.
    """
    kata = [k for k in query.lower().replace(",", " ").split() if k not in {"desa", "kelurahan", "kel", "kab", "kabupaten"}]
    if not kata:
        return []
    gabung = "lower(coalesce(nama,'') || ' ' || coalesce(kecamatan,'') || ' ' || coalesce(kabupaten,''))"
    where = " AND ".join(f"{gabung} LIKE ?" for _ in kata)
    with _lock:
        rows = _connection().execute(
            "SELECT kode, nama, provinsi, kabupaten, kecamatan, lat, lon FROM desa "
            f"WHERE {where} "
            "ORDER BY CASE WHEN lower(nama) = ? THEN 0 WHEN lower(nama) LIKE ? THEN 1 ELSE 2 END, "
            "(lat IS NULL), nama LIMIT ?",
            (*[f"%{k}%" for k in kata], kata[0], f"{kata[0]}%", limit),
        ).fetchall()
    return [dict(row) for row in rows]


def count_desa() -> int:
    with _lock:
        row = _connection().execute("SELECT COUNT(*) AS n FROM desa").fetchone()
    return int(row["n"]) if row else 0


# ------------------------------------------------------------------ fasilitas
def replace_fasilitas(rows: list[dict[str, Any]]) -> int:
    with _lock:
        conn = _connection()
        for row in rows:
            conn.execute(
                "INSERT OR REPLACE INTO fasilitas"
                "(id, osm_id, jenis, nama, lat, lon, alamat, zona_layer, zona_attrs, "
                "zona_fetched_at, sumber) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    row.get("id"),
                    row.get("osm_id"),
                    row.get("jenis"),
                    row.get("nama"),
                    row.get("lat"),
                    row.get("lon"),
                    row.get("alamat"),
                    row.get("zona_layer"),
                    json.dumps(row.get("zona_attrs"), ensure_ascii=False)
                    if row.get("zona_attrs") is not None
                    else None,
                    row.get("zona_fetched_at"),
                    row.get("sumber") or "OpenStreetMap",
                ),
            )
        conn.commit()
    return len(rows)


def update_fasilitas_zona(fasilitas_id: str, layer: str, attrs: dict[str, Any]) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "UPDATE fasilitas SET zona_layer = ?, zona_attrs = ?, zona_fetched_at = ? WHERE id = ?",
            (layer, json.dumps(attrs, ensure_ascii=False), time.time(), fasilitas_id),
        )
        conn.commit()


def list_fasilitas() -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute("SELECT * FROM fasilitas").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["zona_attrs"] = _loads(item.get("zona_attrs"), None)
        result.append(item)
    return result


def count_fasilitas() -> int:
    with _lock:
        row = _connection().execute("SELECT COUNT(*) AS n FROM fasilitas").fetchone()
    return int(row["n"]) if row else 0


# ---------------------------------------------------------------- area cache
def get_area_cache(key: str, max_age: float | None = None) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(
            "SELECT layer, attrs, fetched_at FROM area_cache WHERE key = ?", (key,)
        ).fetchone()
    if row is None:
        return None
    if max_age is not None and time.time() - row["fetched_at"] > max_age:
        return None
    return {
        "layer": row["layer"],
        "attrs": _loads(row["attrs"], None),
        "fetched_at": row["fetched_at"],
    }


def save_area_cache(key: str, layer: str, attrs: Any, fetched_at: float | None = None) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO area_cache(key, layer, attrs, fetched_at) VALUES (?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET layer=excluded.layer, attrs=excluded.attrs, "
            "fetched_at=excluded.fetched_at",
            (key, layer, json.dumps(attrs, ensure_ascii=False), fetched_at or time.time()),
        )
        conn.commit()


# ---------------------------------------------------------------- kesesuaian
def save_kesesuaian(total: int, matched: int, detail: Any) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO kesesuaian(checked_at, total, matched, detail) VALUES (?,?,?,?)",
            (time.time(), total, matched, json.dumps(detail, ensure_ascii=False)),
        )
        conn.commit()


def latest_kesesuaian() -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(
            "SELECT checked_at, total, matched, detail FROM kesesuaian ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if row is None:
        return None
    return {
        "checked_at": row["checked_at"],
        "total": row["total"],
        "matched": row["matched"],
        "detail": _loads(row["detail"], []),
    }


def bump_daily_counter() -> int:
    key = f"daily:{_today()}"
    with _lock:
        conn = _connection()
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        count = int(row["value"]) + 1 if row else 1
        conn.execute(
            "INSERT INTO meta(key, value) VALUES (?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(count)),
        )
        conn.commit()
    return count
