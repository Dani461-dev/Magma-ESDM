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
