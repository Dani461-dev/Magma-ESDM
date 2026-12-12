# RUNBOOK — Peran A (Backend & Infrastruktur)

## 1. Development lokal

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env        # isi MAGMA_APP_ID / MAGMA_SECRET_KEY
# Jika resolver lokal gagal untuk vsi: set MAGMA_RESOLVE_IP dan pakai --loop asyncio
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8787 --loop asyncio
```

Frontend (dev): `cd frontend && npm install && cp .env.example .env && npm run dev`.

Token: bila token sudah didapat manual (menghormati 1 login/jam):

```bash
MAGMA_SEED_TOKEN="<token>" MAGMA_SEED_EXPIRED_AT="YYYY-MM-DD HH:MM:SS" \
  .venv/bin/python scripts/seed_token.py
```

## 2. Penarikan data (urutan prioritas)

```bash
.venv/bin/python scripts/pull_priority.py            # Jumat malam
.venv/bin/python scripts/sync_kajian.py --search Garut --max-pages 5 --with-details
.venv/bin/python scripts/pull_history.py --semeru-pages 20 --other-pages 8   # Sabtu pagi
.venv/bin/python scripts/import_desa.py path/ke/desa.csv        # jika ada dataset
.venv/bin/python scripts/fetch_osm_facilities.py --area both    # OSM, sekali
.venv/bin/python scripts/export_snapshot.py                     # bagikan ke B
```

Snapshot per jam (cron):

```
0 * * * * cd /srv/lensa/backend && .venv/bin/python scripts/export_snapshot.py >> /var/log/lensa-snapshot.log 2>&1
```

## 3. Uji

```bash
cd backend && .venv/bin/python -m pytest -q
cd ../frontend && npm run build && npm run lint
```

## 4. Deploy (Docker + Caddy)

```bash
cp .env.example .env      # isi MAGMA_APP_ID / MAGMA_SECRET_KEY / PUBLIC_BASE_URL
docker compose up -d --build
# web di :80 (Caddy), backend internal di :8787
```

Untuk HTTPS, ganti blok `:80` di `frontend/Caddyfile` menjadi domain, mis.
`lensa.example.org { ... }`, lalu buka port 443. Caddy menerbitkan sertifikat otomatis.

URL publik wajib bisa dibuka juri (target v3.5: Sabtu 17.00).

## 5. Uji mode beku (snapshot)

1. Pastikan ada data tersimpan (`scripts/pull_priority.py`).
2. Kosongkan kredensial: jalankan backend tanpa `MAGMA_APP_ID`/`MAGMA_SECRET_KEY`
   (atau cabut `token`), lalu buka `GET /api/status`.
3. Harapan: `mode="beku"`, `kedaluwarsa=true`, `snapshot_label` berisi
   "Data per ... WIB. Akses API kompetisi telah berakhir."

## 6. Uji koneksi dari server deploy

```bash
.venv/bin/python scripts/check_deploy.py
```

Jika `GetMap` 403: itu WAF upstream. Laporkan ke panitia (mekanisme/path/param/IP
publik/screenshot) dan pakai fallback: legenda + GetFeatureInfo + tabel.

## 7. WMS

- Layer wajib `pmbgi:<nama>`; hanya GetMap/GetFeatureInfo/GetLegendGraphic.
- Cache tile/legenda/GFI 24 jam. Jangan menarik tile massal.
- Probe terbatas: `.venv/bin/python scripts/sample_wms_tiles.py` (berhenti bila 403).

## 8. Insiden kuota

- 429: tunggu `Retry-After`; gateway menangani sekali ulang lalu fallback ke cache.
- Bila login terblokir: pakai `scripts/seed_token.py` untuk token yang sudah ada.

---

# Runbook modul Lensa (data science, `lensa/`)

## RUNBOOK Backend Lensa

### Prasyarat
- Python 3.12+
- `.env` berisi `MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, `MAGMA_URL` (tanpa commit)

### Jalankan lokal
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn lensa.app.main:app --reload --host 127.0.0.1 --port 8000
```

### Ingest (proses terpisah)
```bash
python -m lensa.app.ingest.jobs once
python -m lensa.app.ingest.jobs loop --interval 300
python -m lensa.app.ingest.backfill SMR 2015-05-01
```

### Probe aman (tanpa cetak kredensial)
```bash
python -m lensa.probe status
python -m lensa.probe arsip SMR
```

### Mode aman token (hindari login ulang)
- Client menyimpan token di `.token.json` dan reuse otomatis.
- Saat window login MAGMA terkunci, bisa set env manual:
  - `MAGMA_TOKEN=...`
  - `MAGMA_TOKEN_EXPIRED_AT=...` (opsional)

### Cek kesehatan
- `GET /api/v1/health` (status degraded bila belum ada ingest sukses)
- `GET /api/status/SMR` (harus fail-closed `unavailable` bila data basi)

### Docker
```bash
docker compose up --build
```
Pastikan `.env` ada (tidak ikut image) dan folder `data/` dipersist.

### Jika MAGMA down / kredensial nonaktif
- Jangan login berulang.
- API tetap jalan dari snapshot SQLite (`data/lensa.sqlite`).
- Status akan fail-closed jadi `unavailable` saat snapshot basi (>15 menit).
- Frontend tampilkan banner mode beku/snapshot.
