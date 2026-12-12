from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .config import get_settings

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS cache (
    cache_key TEXT PRIMARY KEY,
    endpoint TEXT NOT NULL,
    params_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    status_code INTEGER NOT NULL,
    body_json TEXT,
    source_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    status_code INTEGER,
    kind TEXT NOT NULL DEFAULT 'api'
);
CREATE INDEX IF NOT EXISTS idx_calls_ts ON calls(ts);
CREATE INDEX IF NOT EXISTS idx_calls_kind_ts ON calls(kind, ts);

CREATE TABLE IF NOT EXISTS volcano (
    code TEXT PRIMARY KEY,
    nama TEXT NOT NULL,
    lat REAL,
    lon REAL,
    elevation_m REAL,
    smithsonian_id TEXT,
    province TEXT,
    district TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS volcano_status_snapshot (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL,
    level INTEGER,
    nama_level TEXT,
    tanggal TEXT,
    source_url TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    raw_json TEXT,
    is_current INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY(code) REFERENCES volcano(code)
);
CREATE INDEX IF NOT EXISTS idx_vss_code_current ON volcano_status_snapshot(code, is_current);
CREATE INDEX IF NOT EXISTS idx_vss_fetched_at ON volcano_status_snapshot(fetched_at);

CREATE TABLE IF NOT EXISTS var_report (
    noticenumber TEXT PRIMARY KEY,
    code TEXT NOT NULL,
    tanggal TEXT,
    periode TEXT,
    jenis_laporan TEXT,
    dibuat_oleh TEXT,
    visual_json TEXT,
    klimatologi_json TEXT,
    gempa_json TEXT,
    rekomendasi TEXT,
    status_level INTEGER,
    source_url TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    raw_json TEXT NOT NULL,
    FOREIGN KEY(code) REFERENCES volcano(code)
);
CREATE INDEX IF NOT EXISTS idx_var_code_tanggal ON var_report(code, tanggal);
CREATE INDEX IF NOT EXISTS idx_var_tanggal ON var_report(tanggal);

CREATE TABLE IF NOT EXISTS region (
    id TEXT NOT NULL,
    jenis TEXT NOT NULL, -- province|city|district
    nama TEXT NOT NULL,
    parent_id TEXT,
    PRIMARY KEY(jenis, id)
);
CREATE INDEX IF NOT EXISTS idx_region_parent ON region(jenis, parent_id);

CREATE TABLE IF NOT EXISTS region_map (
    volcano_code TEXT NOT NULL,
    city_id TEXT NOT NULL,
    note TEXT,
    PRIMARY KEY(volcano_code, city_id),
    FOREIGN KEY(volcano_code) REFERENCES volcano(code)
);

CREATE TABLE IF NOT EXISTS ground_movement (
    id TEXT PRIMARY KEY,
    judul TEXT,
    provinsi_id TEXT,
    provinsi TEXT,
    city_id TEXT,
    kabupaten_kota TEXT,
    kecamatan TEXT,
    kelurahan TEXT,
    tanggal TEXT,
    deskripsi TEXT,
    kerentanan TEXT,
    rekomendasi_ringkas TEXT,
    source_url TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    raw_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_gm_city_tanggal ON ground_movement(city_id, tanggal);
CREATE INDEX IF NOT EXISTS idx_gm_tanggal ON ground_movement(tanggal);

CREATE TABLE IF NOT EXISTS ground_movement_rekomendasi (
    gm_id TEXT NOT NULL,
    urutan INTEGER NOT NULL,
    teks_html TEXT NOT NULL,
    PRIMARY KEY(gm_id, urutan),
    FOREIGN KEY(gm_id) REFERENCES ground_movement(id)
);

CREATE TABLE IF NOT EXISTS recommendation_category (
    sumber TEXT NOT NULL, -- var|gm
    sumber_id TEXT NOT NULL,
    kategori TEXT NOT NULL,
    aturan TEXT NOT NULL,
    PRIMARY KEY(sumber, sumber_id, kategori)
);
CREATE INDEX IF NOT EXISTS idx_reccat_kategori ON recommendation_category(kategori);

CREATE TABLE IF NOT EXISTS quake_sentence (
    noticenumber TEXT NOT NULL,
    idx INTEGER NOT NULL,
    jenis TEXT,
    jumlah INTEGER,
    kalimat_asli TEXT NOT NULL,
    parsed_json TEXT,
    PRIMARY KEY(noticenumber, idx),
    FOREIGN KEY(noticenumber) REFERENCES var_report(noticenumber)
);

CREATE TABLE IF NOT EXISTS ingest_run (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job TEXT NOT NULL,
    mulai TEXT NOT NULL,
    selesai TEXT,
    status TEXT NOT NULL,
    jumlah INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    kursor_json TEXT
);
CREATE INDEX IF NOT EXISTS idx_ingest_run_job ON ingest_run(job, id DESC);

CREATE TABLE IF NOT EXISTS conformity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu TEXT NOT NULL,
    code TEXT NOT NULL,
    hasil TEXT NOT NULL, -- ok|mismatch|unavailable
    nilai_per_sumber_json TEXT NOT NULL,
    catatan TEXT
);
CREATE INDEX IF NOT EXISTS idx_conformity_code_waktu ON conformity_log(code, waktu DESC);
"""


def connect(db_path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


@contextmanager
def db_session(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    con = connect(db_path)
    try:
        yield con
        con.commit()
    finally:
        con.close()
