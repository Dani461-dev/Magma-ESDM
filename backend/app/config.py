from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _get(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return default if value is None or value == "" else value


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "") or default)
    except (TypeError, ValueError):
        return default


MAGMA_BASE_URL = _get("MAGMA_BASE_URL", "https://vsi.esdm.go.id/data").rstrip("/")
MAGMA_APP_ID = _get("MAGMA_APP_ID")
MAGMA_SECRET_KEY = _get("MAGMA_SECRET_KEY")
# Opsional: token MAGMA yang sudah ada. Dipakai sebagai token awal bila database belum punya token,
# supaya server baru tidak memakai jatah login (1 kali per jam per kredensial). Ditolak MAGMA (401)
# berarti token ini dibuang dan login biasa dilakukan.
MAGMA_TOKEN = _get("MAGMA_TOKEN")
MAGMA_TOKEN_EXPIRED_AT = _get("MAGMA_TOKEN_EXPIRED_AT")

# Development-only DNS override. The public PKN resolver may fail for the
# vsi subdomain; set this to the verified IP to keep hostname/SNI intact.
MAGMA_RESOLVE_IP = _get("MAGMA_RESOLVE_IP")
MAGMA_RESOLVE_HOST = "vsi.esdm.go.id"

DATA_DIR = Path(_get("MAGMA_DATA_DIR", str(BACKEND_DIR / "data")))
DB_PATH = Path(_get("MAGMA_DB_PATH", str(DATA_DIR / "magma.sqlite3")))
WMS_CACHE_DIR = Path(_get("MAGMA_WMS_CACHE_DIR", str(BACKEND_DIR / ".cache" / "wms")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
WMS_CACHE_DIR.mkdir(parents=True, exist_ok=True)

PORT = _int("PORT", 8787)
THROTTLE_PER_MINUTE = _int("THROTTLE_PER_MINUTE", 40)
DAILY_LIMIT = _int("DAILY_LIMIT", 5000)
FETCH_TIMEOUT = _int("FETCH_TIMEOUT", 30)
LOGIN_MIN_INTERVAL = 3600
WMS_CACHE_TTL = _int("WMS_CACHE_TTL", 86400)

ALLOW_ORIGINS = [s.strip() for s in _get("ALLOW_ORIGINS", "*").split(",") if s.strip()]

# v3.5: status fails closed after this many minutes without a verified fetch.
FREEZE_MAX_AGE_MIN = _int("FREEZE_MAX_AGE_MIN", 15)
PUBLIC_BASE_URL = _get("PUBLIC_BASE_URL", "http://localhost:5173").rstrip("/")
SNAPSHOT_PATH = Path(_get("MAGMA_SNAPSHOT_PATH", str(DATA_DIR / "snapshot.sqlite")))
# Arsip versi rekomendasi milik modul data-science (tabel rekomendasi_versi), dipakai Cek SOP.
VERSI_DB_PATH = Path(_get("LENSA_VERSI_DB_PATH", str(BACKEND_DIR.parent / "data" / "snapshot.sqlite")))
OSM_DIR = Path(_get("MAGMA_OSM_DIR", str(DATA_DIR / "osm")))
AREA_CACHE_TTL = _int("AREA_CACHE_TTL", 21600)
KAJIAN_RADIUS_DEFAULT_KM = float(_get("KAJIAN_RADIUS_DEFAULT_KM", "10"))
DESA_LIMIT = _int("DESA_LIMIT", 20)

# Garut & Lumajang (for one-time OSM facility pull / WMS tile sampler).
GARUT_BBOX = (107.20, -7.75, 108.10, -6.90)
LUMAJANG_BBOX = (112.85, -8.45, 113.35, -7.90)

# --- Server-side scheduler (Bagian 6.5, 14.4) ---
# Refresh status resmi & jalankan uji kesesuaian tanpa login tambahan.
# Default OFF supaya dev/test tidak memanggil API MAGMA. Nyalakan di server
# dengan SCHEDULER_ENABLED=1.
SCHEDULER_ENABLED = _get("SCHEDULER_ENABLED", "0").lower() in ("1", "true", "yes", "on")
SCHEDULER_STATUS_SEC = _int("SCHEDULER_STATUS_SEC", 300)
SCHEDULER_KESESUAIAN_SEC = _int("SCHEDULER_KESESUAIAN_SEC", 900)
SCHEDULER_SNAPSHOT_SEC = _int("SCHEDULER_SNAPSHOT_SEC", 3600)

# Admin BPBD dan Web Push. Mati sampai dikonfigurasi.
# Akun petugas disimpan di database; buat akun pertama dengan: python scripts/buat_akun.py
ADMIN_SESSION_HOURS = _int("ADMIN_SESSION_HOURS", 8)
# Di belakang reverse proxy (Caddy), alamat IP klien dibaca dari X-Forwarded-For
# (entri paling kanan, yang ditulis proxy sendiri) untuk batas percobaan login.
TRUST_PROXY = _get("TRUST_PROXY", "0").lower() in ("1", "true", "yes", "on")
# Draf otomatis untuk BPBD: perubahan rekomendasi PVMBG sejak sekian hari lalu.
DETEKSI_HARI = _int("DETEKSI_HARI", 45)
# Kunci VAPID dibuat dengan: python scripts/buat_vapid.py
VAPID_PUBLIC_KEY = _get("VAPID_PUBLIC_KEY")
VAPID_PRIVATE_KEY = _get("VAPID_PRIVATE_KEY")
VAPID_SUBJECT = _get("VAPID_SUBJECT", "mailto:lensa@example.org")

SOURCE = "MAGMA Indonesia, PVMBG"
DISCLAIMER = "Aplikasi ini bukan kanal peringatan resmi PVMBG"
DERIVED_LABEL = "Informasi turunan Lensa, bukan informasi resmi PVMBG"
STATUS_UNVERIFIED = "Status terkini tidak dapat diverifikasi — lihat MAGMA"
SNAPSHOT_BANNER = (
    "Data per {waktu} WIB. Akses API kompetisi telah berakhir. "
    "Cek MAGMA untuk informasi terkini."
)
FACILITY_SOURCE_LABEL = "Data fasilitas dari OpenStreetMap, mungkin tidak lengkap."

# Endpoints that may be called with the stakeholder bearer token.
ALLOWED_PREFIXES = (
    "/api/v2/volcano",
    "/api/v2/ground-movement",
    "/api/v2/earthquake-tsunami",
    "/api/v2/area/",
    "/api/v2/geohazard-dashboard/",
    "/api/v2/home/esdm",
    "/api/v2/press-release",
)

PUBLIC_PREFIXES = (
    "/api/public/cap/",
    "/api/public/geohazard/",
)


def apply_dns_override() -> None:
    """Map MAGMA_RESOLVE_HOST to MAGMA_RESOLVE_IP inside this process only.

    Keeps the real hostname in the URL so TLS SNI and the Host header stay
    correct, while bypassing a broken local resolver.
    """
    if not MAGMA_RESOLVE_IP:
        return

    import socket

    original = socket.getaddrinfo

    host_bytes = MAGMA_RESOLVE_HOST.encode()

    def patched(host, port, *args, **kwargs):  # type: ignore[no-untyped-def]
        if host == MAGMA_RESOLVE_HOST or host == host_bytes:
            host = MAGMA_RESOLVE_IP
        return original(host, port, *args, **kwargs)

    socket.getaddrinfo = patched  # type: ignore[assignment]
