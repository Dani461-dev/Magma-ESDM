# Lensa MAGMA

**Rekomendasi sebagai data.** Lensa MAGMA mengubah rekomendasi resmi PVMBG dari teks
panjang menjadi data terstruktur yang **dilacak perubahannya**, **dicari berdasarkan
lokasi**, dan **dibaca sistem lain** — tanpa mengubah isi resminya.

> Aplikasi ini **bukan** kanal peringatan resmi PVMBG. Selalu rujuk
> [magma.esdm.go.id](https://magma.esdm.go.id).

## Masalah → fitur

| Bukti | Fitur Lensa |
|---|---|
| Marapi 2023: larangan 3 km tidak masuk SOP pendakian | Jejak Rekomendasi + Lembar Perubahan + feed |
| Raung 2015: rekomendasi 3 km vs rencana daerah 20 km | Jejak Rekomendasi (angka resmi terkini + riwayat) |
| Garut/Cianjur/Bandung Barat: pemda kehilangan jejak kajian | Peta Kajian Sekitar + kasus mirip + Lembar Desa |

## Rantai dampak ke ketangguhan masyarakat

```
Rekomendasi & zona resmi PVMBG (teks panjang, tersebar, mudah terlupa)
        ▼
Lensa: jejak perubahan · zona resmi di satu titik · kajian sekitar · kasus mirip
        ├─► BPBD/pemda ──────────► keputusan relokasi ke lahan yang sudah dikaji
        ├─► pengelola wisata ────► SOP memuat larangan PVMBG terbaru
        └─► perangkat desa/Destana ► Lembar Desa dibacakan & ditempel
        ▼
Warga calon relokasi, pendaki & wisatawan, warga bantaran sungai terlindungi
```

## Teknologi

- **Backend (Peran A)**: Python, FastAPI, httpx, SQLite, Docker, Caddy.
- **Frontend**: Vite + React + TypeScript + TanStack Query + Leaflet (+ Capacitor Android/iOS).
- **Data science (Peran B)**: analisis rekomendasi & kajian (versi, diff, ekstraksi,
  haversine, kasus mirip, kategori).

## Peran A — Backend & Infrastruktur (bagian ini)

- **Gerbang API MAGMA**: token tunggal (1 login/jam), throttle 40/menit, kuota 5000/hari,
  `Retry-After`, allowlist endpoint, cache SQLite (`raw_json`, `source_endpoint`,
  `fetched_at`).
- **Status resmi**: `/api/status`, gagal-tertutup 15 menit, **mode snapshot beku** otomatis.
- **Rekomendasi sebagai data**: `/api/rekomendasi/{kode}`, `terkini.json`, Atom feed,
  Lembar Perubahan.
- **Zona resmi & cek titik**: `POST /api/cek-titik`, `POST /api/zona-resmi` (GetFeatureInfo
  `ga_rek`, `KRB_GA_2023_KSP`, `zkgt_indonesia`, `prakiraan_{tahun}_{bulan}`) — atribut
  dikutip apa adanya.
- **Kajian**: `/api/kajian-sekitar` (haversine + flag relokasi), `/api/kasus-mirip/{id}`.
- **Desa/fasilitas/lembar**: `/api/desa`, `/api/fasilitas` + CSV, `POST /api/lembar-desa/titik`.
- **Proxy WMS** `/api/peta/wms` (cache 24 jam, tanpa tarikan massal).
- **Kesesuaian**: `/api/kesesuaian` ("N/N cocok").

Detail endpoint: [`docs/ENDPOINTS.md`](docs/ENDPOINTS.md) · Operasional:
[`docs/RUNBOOK.md`](docs/RUNBOOK.md) · Keamanan: [`docs/SECURITY.md`](docs/SECURITY.md) ·
Data & lisensi: [`docs/DATA.md`](docs/DATA.md).

## Instalasi (dev)

```bash
# Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # isi MAGMA_APP_ID / MAGMA_SECRET_KEY
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8787 --loop asyncio

# Frontend
cd ../frontend
npm install
cp .env.example .env          # VITE_API_BASE_URL=http://localhost:8787
npm run dev
```

Jika resolver lokal gagal untuk `vsi.esdm.go.id`, set `MAGMA_RESOLVE_IP` (IP terverifikasi)
dan jalankan uvicorn dengan `--loop asyncio`.

## Menarik data

```bash
cd backend
.venv/bin/python scripts/pull_priority.py
.venv/bin/python scripts/sync_kajian.py --search Garut --max-pages 5 --with-details
.venv/bin/python scripts/pull_history.py --semeru-pages 20 --other-pages 8
.venv/bin/python scripts/fetch_osm_facilities.py --area both      # OSM (ODbL)
.venv/bin/python scripts/import_desa.py path/desa.csv             # gazetir Kemendagri
.venv/bin/python scripts/export_snapshot.py                       # snapshot per jam (tanpa token)
```

## Deploy (Docker + Caddy)

```bash
cp .env.example .env      # MAGMA_APP_ID / MAGMA_SECRET_KEY / PUBLIC_BASE_URL
docker compose up -d --build
```

Uji koneksi dari server deploy: `.venv/bin/python scripts/check_deploy.py`.
Catatan: WMS `GetMap` saat ini ditolak WAF upstream (403); gunakan legenda + GetFeatureInfo
+ tabel (lihat RUNBOOK).

## Uji

```bash
cd backend && .venv/bin/python -m pytest -q      # 23 tes
cd ../frontend && npm run build && npm run lint
```

## Android / iOS

```bash
cd frontend && npm run build && npx cap sync
npx cap open android     # Android Studio
npx cap open ios         # Xcode (macOS)
```

## Kepatuhan

- Kredensial hanya di server; frontend hanya memanggil API Lensa.
- Status/rekomendasi **verbatim**; informasi turunan diberi label
  "Informasi turunan Lensa, bukan informasi resmi PVMBG".
- Setiap tampilan data bencana memuat sumber, waktu, dan disclaimer.
- Data kedaluwarsa ditandai; mode beku tidak menampilkan data sebagai kondisi terkini.
- Teks MAGMA di-escape; koordinat "Lokasi saya sekarang" tidak disimpan.
- Ringkasan: [`docs/compliance.md`](docs/compliance.md).

## Struktur

```
backend/   FastAPI gateway, cache SQLite, tabel domain, WMS proxy, scripts, tests
frontend/  Vite React app (+ Capacitor android/ios)
docs/      ENDPOINTS, RUNBOOK, SECURITY, DATA, compliance, kontrak JSON, demo
docker-compose.yml, frontend/Caddyfile, .github/workflows/ci.yml, .gitleaks.toml
```

Prototipe untuk MAGMA API Hackathon 2026. Sumber data: MAGMA Indonesia, PVMBG.
