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
        CREATE INDEX IF NOT EXISTS idx_desa_wilayah ON desa(provinsi, kabupaten, kecamatan);
        CREATE TABLE IF NOT EXISTS wilayah_titik (
            kode TEXT PRIMARY KEY,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            tingkat TEXT NOT NULL,
            diambil REAL NOT NULL
        );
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

        -- Instansi (mis. BPBD Garut) dan akun pegawainya. Satu dashboard per instansi.
        CREATE TABLE IF NOT EXISTS instansi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL UNIQUE COLLATE NOCASE,
            kabupaten TEXT NOT NULL,
            aktif INTEGER DEFAULT 1,
            dibuat_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS petugas_akun (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instansi_id INTEGER NOT NULL,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            nama TEXT NOT NULL,
            peran TEXT NOT NULL DEFAULT 'petugas',
            password_hash TEXT NOT NULL,
            wajib_ganti INTEGER DEFAULT 1,
            aktif INTEGER DEFAULT 1,
            dibuat_at REAL NOT NULL,
            terakhir_masuk_at REAL
        );

        -- Admin BPBD: sesi (hanya hash token), log audit, persetujuan lembar.
        CREATE TABLE IF NOT EXISTS admin_sesi (
            token_hash TEXT PRIMARY KEY,
            petugas TEXT NOT NULL,
            dibuat_at REAL NOT NULL,
            kedaluwarsa_at REAL NOT NULL,
            dicabut INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS admin_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu REAL NOT NULL,
            petugas TEXT,
            aksi TEXT NOT NULL,
            sasaran TEXT,
            detail TEXT,
            ip TEXT
        );
        CREATE TABLE IF NOT EXISTS lembar_tinjauan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            desa_kode TEXT NOT NULL,
            desa_nama TEXT,
            kecamatan TEXT,
            kabupaten TEXT,
            lat REAL,
            lon REAL,
            catatan TEXT,
            petugas TEXT NOT NULL,
            disetujui_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_tinjauan_desa ON lembar_tinjauan(desa_kode, disetujui_at);

        -- Ikuti tempat: notifikasi di aplikasi + langganan Web Push.
        -- Langganan hanya menyimpan endpoint push browser dan kode desa yang diikuti:
        -- tanpa nama, nomor HP, atau lokasi pengguna.
        CREATE TABLE IF NOT EXISTS notifikasi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tinjauan_id INTEGER,
            desa_kode TEXT NOT NULL,
            judul TEXT NOT NULL,
            isi TEXT NOT NULL,
            url TEXT,
            dibuat_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_notifikasi_desa ON notifikasi(desa_kode, dibuat_at);
        CREATE TABLE IF NOT EXISTS push_langganan (
            endpoint TEXT PRIMARY KEY,
            p256dh TEXT NOT NULL,
            auth TEXT NOT NULL,
            dibuat_at REAL NOT NULL,
            diperbarui_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS push_ikuti (
            endpoint TEXT NOT NULL,
            desa_kode TEXT NOT NULL,
            PRIMARY KEY (endpoint, desa_kode)
        );
        CREATE INDEX IF NOT EXISTS idx_push_ikuti_desa ON push_ikuti(desa_kode);

        -- Draf laporan otomatis: dibuat sistem saat data PVMBG berubah, dikirim
        -- ke pengikut hanya setelah petugas BPBD menyetujui.
        CREATE TABLE IF NOT EXISTS laporan_draf (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kunci TEXT NOT NULL UNIQUE,
            jenis TEXT NOT NULL,
            kode_gunung TEXT,
            nama_gunung TEXT,
            kabupaten_gunung TEXT,
            judul TEXT NOT NULL,
            kutipan_pvmbg TEXT,
            kutipan_lama TEXT,
            ringkasan_json TEXT,
            tanggal_sumber TEXT,
            desa_json TEXT,
            status TEXT NOT NULL DEFAULT 'menunggu',
            dibuat_at REAL NOT NULL,
            ditinjau_at REAL,
            petugas TEXT,
            instansi TEXT,
            catatan_bpbd TEXT,
            desa_dikirim_json TEXT,
            alasan_tolak TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_draf_status ON laporan_draf(status, dibuat_at);
        """
    )
    # Kolom tambahan untuk tabel yang sudah ada di database lama.
    for tabel, kolom in (
        ("admin_sesi", "akun_id INTEGER"),
        ("admin_audit", "instansi_id INTEGER"),
        ("lembar_tinjauan", "instansi_id INTEGER"),
        ("laporan_draf", "instansi_id INTEGER"),
    ):
        try:
            conn.execute(f"ALTER TABLE {tabel} ADD COLUMN {kolom}")
        except sqlite3.OperationalError:
            pass
    conn.commit()


def save_response(endpoint: str, params: str, raw: str, status: int = 200) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO responses(endpoint, params, fetched_at, status, raw) VALUES (?,?,?,?,?)",
            (endpoint, params, time.time(), status, raw),
        )
        conn.commit()


def seed_responses(rows: list[list[Any]]) -> int:
    """Masukkan respons arsip (endpoint, params, fetched_at, raw) yang belum ada. Mengembalikan jumlah baru."""
    baru = 0
    with _lock:
        conn = _connection()
        for endpoint, params, fetched_at, raw in rows:
            ada = conn.execute(
                "SELECT 1 FROM responses WHERE endpoint = ? AND params = ? LIMIT 1", (endpoint, params)
            ).fetchone()
            if ada:
                continue
            conn.execute(
                "INSERT INTO responses(endpoint, params, fetched_at, status, raw) VALUES (?,?,?,?,?)",
                (endpoint, params, fetched_at, 200, raw),
            )
            baru += 1
        conn.commit()
    return baru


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


# ---------------------------------------------------------------- desa (satu)
def get_desa(kode: str) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(
            "SELECT kode, nama, provinsi, kabupaten, kecamatan, lat, lon FROM desa WHERE kode = ?",
            (kode,),
        ).fetchone()
    return dict(row) if row else None


def desa_by_nama(nama: str, kabupaten: str) -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute(
            "SELECT kode, nama, provinsi, kabupaten, kecamatan, lat, lon FROM desa "
            "WHERE lower(nama) = lower(?) AND lower(kabupaten) LIKE lower(?) LIMIT 5",
            (nama, f"%{kabupaten}%"),
        ).fetchall()
    return [dict(row) for row in rows]


def desa_berkoordinat() -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute(
            "SELECT kode, nama, provinsi, kabupaten, kecamatan, lat, lon FROM desa "
            "WHERE lat IS NOT NULL AND lon IS NOT NULL"
        ).fetchall()
    return [dict(row) for row in rows]


# ---------------------------------------------------------------- admin sesi
def simpan_sesi(token_hash: str, akun_id: int, petugas: str, kedaluwarsa_at: float) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO admin_sesi(token_hash, akun_id, petugas, dibuat_at, kedaluwarsa_at) VALUES (?,?,?,?,?)",
            (token_hash, akun_id, petugas, time.time(), kedaluwarsa_at),
        )
        conn.execute("DELETE FROM admin_sesi WHERE kedaluwarsa_at < ?", (time.time() - 86400,))
        conn.commit()


def ambil_sesi(token_hash: str) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(
            "SELECT s.token_hash, s.dibuat_at, s.kedaluwarsa_at, s.dicabut, s.akun_id, "
            "a.username, a.nama, a.peran, a.wajib_ganti, a.aktif AS akun_aktif, "
            "i.id AS instansi_id, i.nama AS instansi, i.kabupaten, i.aktif AS instansi_aktif "
            "FROM admin_sesi s JOIN petugas_akun a ON a.id = s.akun_id "
            "JOIN instansi i ON i.id = a.instansi_id WHERE s.token_hash = ?",
            (token_hash,),
        ).fetchone()
    return dict(row) if row else None


def cabut_sesi(token_hash: str) -> None:
    with _lock:
        conn = _connection()
        conn.execute("UPDATE admin_sesi SET dicabut = 1 WHERE token_hash = ?", (token_hash,))
        conn.commit()


# --------------------------------------------------------------- admin audit
def catat_audit(
    aksi: str,
    petugas: str | None = None,
    sasaran: str | None = None,
    detail: Any = None,
    ip: str | None = None,
    instansi_id: int | None = None,
) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO admin_audit(waktu, petugas, aksi, sasaran, detail, ip, instansi_id) VALUES (?,?,?,?,?,?,?)",
            (
                time.time(),
                petugas,
                aksi,
                sasaran,
                json.dumps(detail, ensure_ascii=False) if detail is not None else None,
                ip,
                instansi_id,
            ),
        )
        conn.commit()


def daftar_audit(limit: int = 100, instansi_id: int | None = None) -> list[dict[str, Any]]:
    with _lock:
        if instansi_id is None:
            rows = _connection().execute(
                "SELECT id, waktu, petugas, aksi, sasaran, detail, ip, instansi_id FROM admin_audit "
                "ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = _connection().execute(
                "SELECT id, waktu, petugas, aksi, sasaran, detail, ip, instansi_id FROM admin_audit "
                "WHERE instansi_id = ? ORDER BY id DESC LIMIT ?",
                (instansi_id, limit),
            ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["detail"] = _loads(item.get("detail"), None)
        result.append(item)
    return result


# ------------------------------------------------------------ lembar tinjauan
def simpan_tinjauan(
    desa: dict[str, Any], lat: float | None, lon: float | None, catatan: str | None, petugas: str,
    instansi_id: int | None = None,
) -> dict[str, Any]:
    with _lock:
        conn = _connection()
        cur = conn.execute(
            "INSERT INTO lembar_tinjauan(desa_kode, desa_nama, kecamatan, kabupaten, lat, lon, "
            "catatan, petugas, disetujui_at, instansi_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                desa["kode"],
                desa.get("nama"),
                desa.get("kecamatan"),
                desa.get("kabupaten"),
                lat,
                lon,
                catatan,
                petugas,
                time.time(),
                instansi_id,
            ),
        )
        row = conn.execute("SELECT * FROM lembar_tinjauan WHERE id = ?", (cur.lastrowid,)).fetchone()
        conn.commit()
    return dict(row)


def daftar_tinjauan(limit: int = 50, instansi_id: int | None = None) -> list[dict[str, Any]]:
    with _lock:
        if instansi_id is None:
            rows = _connection().execute("SELECT * FROM lembar_tinjauan ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = _connection().execute(
                "SELECT * FROM lembar_tinjauan WHERE instansi_id = ? ORDER BY id DESC LIMIT ?", (instansi_id, limit)
            ).fetchall()
    return [dict(row) for row in rows]


def tinjauan_terakhir(kode_list: list[str]) -> dict[str, dict[str, Any]]:
    if not kode_list:
        return {}
    tanda = ",".join("?" for _ in kode_list)
    with _lock:
        rows = _connection().execute(
            f"SELECT * FROM lembar_tinjauan WHERE desa_kode IN ({tanda}) ORDER BY id ASC",
            tuple(kode_list),
        ).fetchall()
    return {row["desa_kode"]: dict(row) for row in rows}


# ----------------------------------------------------------------- notifikasi
def simpan_notifikasi(tinjauan_id: int, desa_kode: str, judul: str, isi: str, url: str) -> dict[str, Any]:
    with _lock:
        conn = _connection()
        cur = conn.execute(
            "INSERT INTO notifikasi(tinjauan_id, desa_kode, judul, isi, url, dibuat_at) VALUES (?,?,?,?,?,?)",
            (tinjauan_id, desa_kode, judul, isi, url, time.time()),
        )
        row = conn.execute("SELECT * FROM notifikasi WHERE id = ?", (cur.lastrowid,)).fetchone()
        conn.commit()
    return dict(row)


def daftar_notifikasi(kode_list: list[str], limit: int = 50) -> list[dict[str, Any]]:
    if not kode_list:
        return []
    tanda = ",".join("?" for _ in kode_list)
    with _lock:
        rows = _connection().execute(
            f"SELECT id, desa_kode, judul, isi, url, dibuat_at FROM notifikasi "
            f"WHERE desa_kode IN ({tanda}) ORDER BY id DESC LIMIT ?",
            (*kode_list, limit),
        ).fetchall()
    return [dict(row) for row in rows]


# ------------------------------------------------------------------ web push
def simpan_langganan(endpoint: str, p256dh: str, auth: str, kode_list: list[str]) -> None:
    sekarang = time.time()
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO push_langganan(endpoint, p256dh, auth, dibuat_at, diperbarui_at) "
            "VALUES (?,?,?,?,?) ON CONFLICT(endpoint) DO UPDATE SET "
            "p256dh=excluded.p256dh, auth=excluded.auth, diperbarui_at=excluded.diperbarui_at",
            (endpoint, p256dh, auth, sekarang, sekarang),
        )
        conn.execute("DELETE FROM push_ikuti WHERE endpoint = ?", (endpoint,))
        conn.executemany(
            "INSERT OR IGNORE INTO push_ikuti(endpoint, desa_kode) VALUES (?,?)",
            [(endpoint, kode) for kode in kode_list],
        )
        conn.commit()


def hapus_langganan(endpoint: str) -> bool:
    with _lock:
        conn = _connection()
        conn.execute("DELETE FROM push_ikuti WHERE endpoint = ?", (endpoint,))
        cur = conn.execute("DELETE FROM push_langganan WHERE endpoint = ?", (endpoint,))
        conn.commit()
    return cur.rowcount > 0


def langganan_untuk_desa(desa_kode: str) -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute(
            "SELECT l.endpoint, l.p256dh, l.auth FROM push_langganan l "
            "JOIN push_ikuti i ON i.endpoint = l.endpoint WHERE i.desa_kode = ?",
            (desa_kode,),
        ).fetchall()
    return [dict(row) for row in rows]


def hitung_langganan() -> int:
    with _lock:
        row = _connection().execute("SELECT COUNT(*) AS n FROM push_langganan").fetchone()
    return int(row["n"]) if row else 0


def desa_diikuti() -> list[str]:
    """Kode desa yang punya pengikut push (tanpa data pengikutnya)."""
    with _lock:
        rows = _connection().execute("SELECT DISTINCT desa_kode FROM push_ikuti").fetchall()
    return [row["desa_kode"] for row in rows]


def langganan_untuk_banyak_desa(kode_list: list[str]) -> list[dict[str, Any]]:
    """Satu baris per perangkat, walau perangkat itu mengikuti beberapa desa terdampak."""
    if not kode_list:
        return []
    tanda = ",".join("?" for _ in kode_list)
    with _lock:
        rows = _connection().execute(
            "SELECT l.endpoint, l.p256dh, l.auth, MIN(i.desa_kode) AS desa_kode FROM push_langganan l "
            f"JOIN push_ikuti i ON i.endpoint = l.endpoint WHERE i.desa_kode IN ({tanda}) "
            "GROUP BY l.endpoint",
            tuple(kode_list),
        ).fetchall()
    return [dict(row) for row in rows]


# ------------------------------------------------------------- laporan draf
def _draf_keluar(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    item["ringkasan"] = _loads(item.pop("ringkasan_json"), [])
    item["desa"] = _loads(item.pop("desa_json"), [])
    item["desa_dikirim"] = _loads(item.pop("desa_dikirim_json"), [])
    return item


def simpan_draf(draf: dict[str, Any]) -> bool:
    """Simpan draf baru; False kalau kejadian yang sama sudah pernah dibuatkan draf."""
    with _lock:
        conn = _connection()
        cur = conn.execute(
            "INSERT OR IGNORE INTO laporan_draf(kunci, jenis, kode_gunung, nama_gunung, kabupaten_gunung, "
            "judul, kutipan_pvmbg, kutipan_lama, ringkasan_json, tanggal_sumber, desa_json, dibuat_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                draf["kunci"],
                draf["jenis"],
                draf.get("kode_gunung"),
                draf.get("nama_gunung"),
                draf.get("kabupaten_gunung"),
                draf["judul"],
                draf.get("kutipan_pvmbg"),
                draf.get("kutipan_lama"),
                json.dumps(draf.get("ringkasan") or [], ensure_ascii=False),
                draf.get("tanggal_sumber"),
                json.dumps(draf.get("desa") or [], ensure_ascii=False),
                time.time(),
            ),
        )
        conn.commit()
    return cur.rowcount > 0


def daftar_draf(status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    with _lock:
        if status:
            rows = _connection().execute(
                "SELECT * FROM laporan_draf WHERE status = ? ORDER BY tanggal_sumber DESC, id DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = _connection().execute(
                "SELECT * FROM laporan_draf ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
    return [_draf_keluar(row) for row in rows]


def ambil_draf(draf_id: int) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute("SELECT * FROM laporan_draf WHERE id = ?", (draf_id,)).fetchone()
    return _draf_keluar(row) if row else None


def tutup_draf(
    draf_id: int,
    status: str,
    petugas: str,
    *,
    instansi: str | None = None,
    catatan: str | None = None,
    desa_dikirim: list[dict[str, Any]] | None = None,
    alasan_tolak: str | None = None,
    instansi_id: int | None = None,
) -> bool:
    """Ubah draf 'menunggu' menjadi 'dikirim' atau 'ditolak'. False kalau sudah ditinjau petugas lain."""
    with _lock:
        conn = _connection()
        cur = conn.execute(
            "UPDATE laporan_draf SET status = ?, ditinjau_at = ?, petugas = ?, instansi = ?, "
            "catatan_bpbd = ?, desa_dikirim_json = ?, alasan_tolak = ?, instansi_id = ? "
            "WHERE id = ? AND status = 'menunggu'",
            (
                status,
                time.time(),
                petugas,
                instansi,
                catatan,
                json.dumps(desa_dikirim or [], ensure_ascii=False),
                alasan_tolak,
                instansi_id,
                draf_id,
            ),
        )
        conn.commit()
    return cur.rowcount > 0


def notifikasi_laporan(desa_kode: str, judul: str, isi: str, url: str) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "INSERT INTO notifikasi(tinjauan_id, desa_kode, judul, isi, url, dibuat_at) VALUES (NULL,?,?,?,?,?)",
            (desa_kode, judul, isi, url, time.time()),
        )
        conn.commit()



# ------------------------------------------------------------ instansi & akun
def buat_instansi(nama: str, kabupaten: str) -> int:
    with _lock:
        conn = _connection()
        row = conn.execute("SELECT id FROM instansi WHERE nama = ?", (nama,)).fetchone()
        if row:
            return int(row["id"])
        cur = conn.execute(
            "INSERT INTO instansi(nama, kabupaten, dibuat_at) VALUES (?,?,?)", (nama, kabupaten, time.time())
        )
        conn.commit()
    return int(cur.lastrowid)


_AKUN_SQL = (
    "SELECT a.id, a.instansi_id, a.username, a.nama, a.peran, a.password_hash, a.wajib_ganti, a.aktif, "
    "a.dibuat_at, a.terakhir_masuk_at, i.nama AS instansi, i.kabupaten, i.aktif AS instansi_aktif "
    "FROM petugas_akun a JOIN instansi i ON i.id = a.instansi_id "
)


def buat_akun(
    instansi_id: int, username: str, nama: str, peran: str, password_hash: str, wajib_ganti: bool = True
) -> int:
    """sqlite3.IntegrityError kalau nama pengguna sudah dipakai."""
    with _lock:
        conn = _connection()
        cur = conn.execute(
            "INSERT INTO petugas_akun(instansi_id, username, nama, peran, password_hash, wajib_ganti, dibuat_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (instansi_id, username, nama, peran, password_hash, 1 if wajib_ganti else 0, time.time()),
        )
        conn.commit()
    return int(cur.lastrowid)


def get_akun_by_username(username: str) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(_AKUN_SQL + "WHERE a.username = ?", (username,)).fetchone()
    return dict(row) if row else None


def get_akun(akun_id: int) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute(_AKUN_SQL + "WHERE a.id = ?", (akun_id,)).fetchone()
    return dict(row) if row else None


def daftar_akun(instansi_id: int) -> list[dict[str, Any]]:
    with _lock:
        rows = _connection().execute(
            _AKUN_SQL + "WHERE a.instansi_id = ? ORDER BY a.peran = 'koordinator' DESC, a.nama", (instansi_id,)
        ).fetchall()
    return [{k: v for k, v in dict(row).items() if k != "password_hash"} for row in rows]


def set_akun_aktif(akun_id: int, aktif: bool) -> None:
    with _lock:
        conn = _connection()
        conn.execute("UPDATE petugas_akun SET aktif = ? WHERE id = ?", (1 if aktif else 0, akun_id))
        conn.commit()


def set_akun_sandi(akun_id: int, password_hash: str, wajib_ganti: bool) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "UPDATE petugas_akun SET password_hash = ?, wajib_ganti = ? WHERE id = ?",
            (password_hash, 1 if wajib_ganti else 0, akun_id),
        )
        conn.commit()


def catat_masuk_terakhir(akun_id: int) -> None:
    with _lock:
        conn = _connection()
        conn.execute("UPDATE petugas_akun SET terakhir_masuk_at = ? WHERE id = ?", (time.time(), akun_id))
        conn.commit()


def hitung_akun_aktif() -> int:
    with _lock:
        row = _connection().execute(
            "SELECT COUNT(*) AS n FROM petugas_akun a JOIN instansi i ON i.id = a.instansi_id "
            "WHERE a.aktif = 1 AND i.aktif = 1"
        ).fetchone()
    return int(row["n"]) if row else 0


def cabut_sesi_akun(akun_id: int, kecuali_hash: str | None = None) -> None:
    with _lock:
        conn = _connection()
        conn.execute(
            "UPDATE admin_sesi SET dicabut = 1 WHERE akun_id = ? AND token_hash != ?",
            (akun_id, kecuali_hash or ""),
        )
        conn.commit()


def daftar_wilayah(tingkat: str, provinsi: str | None = None, kabupaten: str | None = None, kecamatan: str | None = None) -> list[dict[str, Any]]:
    """Pilihan menu bertingkat: provinsi -> kabupaten/kota -> kecamatan -> desa."""
    with _lock:
        con = _connection()
        if tingkat == "provinsi":
            rows = con.execute("SELECT DISTINCT provinsi AS nama FROM desa WHERE provinsi IS NOT NULL AND provinsi <> '' ORDER BY provinsi").fetchall()
        elif tingkat == "kabupaten":
            rows = con.execute("SELECT DISTINCT kabupaten AS nama FROM desa WHERE provinsi = ? AND kabupaten <> '' ORDER BY kabupaten", (provinsi,)).fetchall()
        elif tingkat == "kecamatan":
            rows = con.execute("SELECT DISTINCT kecamatan AS nama FROM desa WHERE provinsi = ? AND kabupaten = ? AND kecamatan <> '' ORDER BY kecamatan", (provinsi, kabupaten)).fetchall()
        else:
            rows = con.execute(
                "SELECT kode, nama, (lat IS NOT NULL) AS ada_titik FROM desa WHERE provinsi = ? AND kabupaten = ? AND kecamatan = ? ORDER BY nama",
                (provinsi, kabupaten, kecamatan),
            ).fetchall()
    return [dict(r) for r in rows]


def ambil_titik_wilayah(kode: str) -> dict[str, Any] | None:
    with _lock:
        row = _connection().execute("SELECT lat, lon, tingkat FROM wilayah_titik WHERE kode = ?", (kode,)).fetchone()
    return dict(row) if row else None


def simpan_titik_wilayah(kode: str, lat: float, lon: float, tingkat: str) -> None:
    with _lock:
        _connection().execute(
            "INSERT OR REPLACE INTO wilayah_titik (kode, lat, lon, tingkat, diambil) VALUES (?, ?, ?, ?, ?)",
            (kode, lat, lon, tingkat, time.time()),
        )
        _connection().commit()
