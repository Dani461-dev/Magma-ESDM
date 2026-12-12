# Changelog

## 2026-12-12
- Inisialisasi backend Lensa MAGMA (`lensa/app`).
- Tambah `MagmaClient` dengan guard login, throttle, kuota harian, cache SQLite.
- Tambah endpoint P0: `/api/v1/health`, `/api/v1/volcanoes`, `/api/v1/volcanoes/{code}/status`, `/api/v1/volcanoes/{code}/reports`, `/api/v1/reports/{noticenumber}`, `/api/v1/meta/sources`, `/api/v1/meta/conformity`.
- Tambah skema SQLite awal (WAL) untuk volcano, status snapshot, VAR, ingest run, conformity log.
- Tambah dokumentasi backend: `docs/API_LENSA.md`, `docs/BACKEND_ARCHITECTURE.md`.
