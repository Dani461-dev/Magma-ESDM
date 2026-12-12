# RUNBOOK Backend Lensa

## Prasyarat
- Python 3.12+
- `.env` berisi `MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, `MAGMA_URL` (tanpa commit)

## Jalankan lokal
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn lensa.app.main:app --reload --host 127.0.0.1 --port 8000
```

## Ingest (proses terpisah)
```bash
python -m lensa.app.ingest.jobs once
python -m lensa.app.ingest.jobs loop --interval 300
python -m lensa.app.ingest.backfill SMR 2015-05-01
```

## Probe aman (tanpa cetak kredensial)
```bash
python -m lensa.probe status
python -m lensa.probe arsip SMR
```

## Mode aman token (hindari login ulang)
- Client menyimpan token di `.token.json` dan reuse otomatis.
- Saat window login MAGMA terkunci, bisa set env manual:
  - `MAGMA_TOKEN=...`
  - `MAGMA_TOKEN_EXPIRED_AT=...` (opsional)

## Cek kesehatan
- `GET /api/v1/health` (status degraded bila belum ada ingest sukses)
- `GET /api/status/SMR` (harus fail-closed `unavailable` bila data basi)

## Docker
```bash
docker compose up --build
```
Pastikan `.env` ada (tidak ikut image) dan folder `data/` dipersist.

## Jika MAGMA down / kredensial nonaktif
- Jangan login berulang.
- API tetap jalan dari snapshot SQLite (`data/lensa.sqlite`).
- Status akan fail-closed jadi `unavailable` saat snapshot basi (>15 menit).
- Frontend tampilkan banner mode beku/snapshot.
