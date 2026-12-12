# Status Backend (Checkpoint 2 / Peran A)

Tanggal cek: 2026-12-12

## Sudah dikerjakan (kode)
- Gerbang MAGMA (`lensa/magma_client.py`): login 1 sukses/jam, 3 gagal/jam, lock anti login ganda, reuse token `.token.json`, dukung `MAGMA_TOKEN`, throttle 40/menit, batas internal 4500/hari, cache SQLite, retry 401 1x.
- DB SQLite WAL + skema domain/cache/log (`lensa/app/db.py`).
- Ingest worker: volcano list/status, VAR terbaru, ground movement, regions (opsional), conformity check (`lensa/app/services/ingest.py`, `lensa/app/ingest/jobs.py`).
- Backfill VAR dengan kursor (`lensa/app/ingest/backfill.py`).
- Fail-closed status: `get_official_status()` (`lensa/app/services/status.py`).
- FastAPI endpoints P0/P1/kontrak panduan (`lensa/app/main.py`, `lensa/app/routers/*`).
- Proxy WMS backend (`/api/peta/wms`).
- Feed Atom perubahan rekomendasi.
- Dockerfile + docker-compose.
- Dokumen: `docs/API_LENSA.md`, `docs/BACKEND_ARCHITECTURE.md`, `docs/KONTRAK_API_BACKEND.md`, `docs/ENDPOINTS.md`, `docs/RUNBOOK.md`, `docs/SECURITY.md`, `docs/openapi.json`.

## Belum tervalidasi end-to-end (butuh akses MAGMA stabil)
- Probe data asli + 3 cek wajib brief (jumlah GT Garut, bentuk teks gempa/rekomendasi, ukuran arsip Semeru).
- Ingest nyata ke DB dari MAGMA (karena window login/akses sempat 401/403; butuh pakai token valid/reuse saat window aman).
- Bukti end-to-end status `unavailable` saat MAGMA mati (logic/tes sudah ada).
- Verifikasi bentuk respons MAGMA asli vs mapper (perlu sampel respons live).

## Bloker operasional saat ini
- Login MAGMA sempat ditolak (`Invalid app_id or secret_key` saat `.env` rusak, lalu `403 Request Rejected`/limit setelah perbaikan format). Jangan login ulang berulang. Gunakan token reuse/manual.
