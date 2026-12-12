# 🌋 Lensa MAGMA API

> Backend API untuk **Lensa MAGMA** — lapisan data yang menyajikan informasi resmi MAGMA (PVMBG) secara lebih aman, terstruktur, dan siap dipakai frontend.

<p>
  <img alt="Status" src="https://img.shields.io/badge/status-MVP_backend-0ea5e9" />
  <img alt="API" src="https://img.shields.io/badge/API-FastAPI-009688" />
  <img alt="Docs" src="https://img.shields.io/badge/docs-OpenAPI%203.1-6b7280" />
  <img alt="Source" src="https://img.shields.io/badge/sumber-MAGMA%20PVMBG-f97316" />
</p>

> [!IMPORTANT]
> **Lensa MAGMA bukan kanal peringatan resmi PVMBG.**  
> Untuk keputusan keselamatan, selalu rujuk kanal resmi PVMBG/MAGMA.

---

## Daftar Isi

- [Ringkasan](#ringkasan)
- [Quick Links](#quick-links)
- [Prinsip Desain](#prinsip-desain)
- [Mulai Cepat](#mulai-cepat)
- [Base URL & Format](#base-url--format)
- [Konvensi Respons](#konvensi-respons)
- [Aturan Fail-Closed (Penting)](#aturan-fail-closed-penting)
- [Referensi Endpoint](#referensi-endpoint)
  - [Health & Meta](#health--meta)
  - [Status Gunung Api](#status-gunung-api)
  - [Laporan VAR (Volcano Activity Report)](#laporan-var-volcano-activity-report)
  - [Wilayah & Gerakan Tanah](#wilayah--gerakan-tanah)
  - [Rekomendasi / Parser / Kasus Mirip (Turunan)](#rekomendasi--parser--kasus-mirip-turunan)
  - [Peta / WMS Proxy](#peta--wms-proxy)
  - [Lembar Desa](#lembar-desa)
  - [Feed](#feed)
- [Contoh Respons](#contoh-respons)
- [Kode Error](#kode-error)
- [Panduan Frontend](#panduan-frontend)
- [Operasional & Keamanan](#operasional--keamanan)
- [Resource Terkait](#resource-terkait)

---

## Ringkasan

**Lensa MAGMA API** adalah backend yang:

- menjadi **satu-satunya pemanggil MAGMA API** (frontend tidak boleh memanggil MAGMA langsung);
- mengambil data MAGMA ke **SQLite lokal** lewat proses ingest terpisah;
- menyajikan data ke frontend dengan metadata **sumber, waktu ambil, dan status kesegaran**;
- menerapkan **fail-closed** untuk status gunung api (lebih aman: *lebih baik tidak tampil status daripada tampil status salah/lama*).

### Kenapa ada 2 gaya endpoint?

| Gaya | Prefix | Dipakai untuk | Format |
|---|---|---|---|
| **Kontrak Panduan (v3.5)** | `/api/...` | Kontrak frontend tim (status/rekomendasi/cek titik/lembar desa) | JSON langsung (field `sumber/diambil/kedaluwarsa/...`) |
| **API v1 (Envelope)** | `/api/v1/...` | Endpoint backend P0/P1 yang lebih generik & konsisten | Envelope `{ data, sumber, stale, catatan_lensa }` |

Keduanya tersedia agar integrasi frontend tetap mudah sambil menjaga kontrak backend yang rapi.

---

## Quick Links

| Resource | URL |
|---|---|
| Swagger UI (interaktif) | `http://127.0.0.1:8000/docs` |
| OpenAPI JSON | `http://127.0.0.1:8000/openapi.json` |
| Health check | `http://127.0.0.1:8000/api/v1/health` |
| Healthz (simple) | `http://127.0.0.1:8000/healthz` |
| Postman collection (repo) | `docs/postman_collection.json` |
| Kontrak frontend | `docs/KONTRAK_API_BACKEND.md` |

---

## Prinsip Desain

- ✅ **Backend-only ke MAGMA**: kredensial/token MAGMA hanya di backend.
- ✅ **Verbatim**: teks MAGMA (`visual`, `klimatologi`, `gempa`, `rekomendasi`) tidak diparafrase.
- ✅ **Atribusi jelas**: respons menyertakan sumber dan waktu ambil.
- ✅ **Fail-closed**: status basi/mismatch/tidak tersedia → `unavailable`.
- ✅ **Turunan dipisah**: hasil parser/kategori/kasus-mirip ditandai sebagai informasi turunan.
- ✅ **Privasi lokasi**: endpoint lembar desa memakai koordinat untuk hitung respons, **tidak disimpan**.

---

## Mulai Cepat

### 1) Jalankan API (lokal)

```bash
cd "/home/ashvers/Ashvers/Lensa Magma/Magma-ESDM"
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # isi kredensial MAGMA di mesin lokal (jangan commit)
uvicorn lensa.app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2) Jalankan ingest (proses terpisah)

```bash
python -m lensa.app.ingest.jobs once
# atau loop periodik
python -m lensa.app.ingest.jobs loop --interval 300
```

### 3) Backfill arsip VAR (contoh Semeru)

```bash
python -m lensa.app.ingest.backfill SMR 2015-05-01
```

### 4) Docker (opsional)

```bash
docker compose up --build
```

---

## Base URL & Format

- **Base URL lokal:** `http://127.0.0.1:8000`
- **Format:** JSON (`application/json`), kecuali feed Atom (`application/xml`)
- **Timezone:** timestamp disimpan/ditampilkan dalam ISO-8601 (UTC pada data backend)

---

## Konvensi Respons

### A. Envelope (`/api/v1/*`)

Digunakan oleh endpoint v1 agar konsisten.

```json
{
  "data": { "...": "..." },
  "sumber": {
    "url": "https://...",
    "diambil_pada": "2026-12-12T04:55:00Z",
    "umur_detik": 120
  },
  "stale": false,
  "catatan_lensa": null
}
```

**Makna field:**
- `data`: payload utama.
- `sumber`: metadata asal data (URL + waktu ambil + umur).
- `stale`: `true` jika data kosong/basi/layak ditandai tidak segar.
- `catatan_lensa`: catatan buatan Lensa (bukan teks PVMBG).

### B. Kontrak Panduan (`/api/*`)

Digunakan untuk kompatibilitas kontrak frontend tim.

Contoh field umum:
- `sumber` (URL sumber)
- `diambil` (waktu ambil)
- `diterbitkan` (waktu terbit/periode, jika ada)
- `kedaluwarsa` (boolean)
- `turunan` (boolean, untuk hasil olahan Lensa)
- `catatan` (string)

---

## Aturan Fail-Closed (Penting)

Status gunung api **hanya boleh ditampilkan** jika data lolos pemeriksaan aman.

Status akan menjadi `unavailable` jika:
- data status belum ada di DB;
- data status basi (> batas aman, default **15 menit**);
- ada mismatch antar sumber (conformity check);
- data sumber tidak cukup untuk dipastikan.

> [!CAUTION]
> Jika `status == "unavailable"` / `kedaluwarsa == true` (status), frontend **JANGAN** menampilkan level sebagai status aktif.

Contoh (status tidak aman / basi):

```json
{
  "data": {
    "code": "SMR",
    "status": "unavailable",
    "level": null,
    "nama_level": null,
    "tanggal": "2026-12-12"
  },
  "sumber": {
    "url": "https://vsi.esdm.go.id/data/api/v2/volcano/list/status",
    "diambil_pada": "2026-12-12T04:40:00Z",
    "umur_detik": 1200
  },
  "stale": true,
  "catatan_lensa": "Data status lebih lama dari batas aman tampil; status disembunyikan."
}
```

---

## Referensi Endpoint

## Health & Meta

### `GET /api/v1/health`
Cek kesehatan service, status ingest, dan sisa kuota internal MAGMA (counter lokal).

**Response highlights**
- `data.status`: `ok` / `degraded`
- `data.jobs[]`: status job ingest terakhir
- `data.kuota`: pemakaian & sisa kuota internal

### `GET /healthz`
Healthcheck sederhana untuk deploy/container.

### `GET /api/health`
Alias sederhana (pointer ke `/api/v1/health`).

### `GET /api/v1/meta/sources`
Daftar sumber data/atribusi MAGMA yang digunakan backend.

### `GET /api/v1/meta/conformity`
Log hasil uji kesesuaian status per gunung (antar sumber MAGMA).

---

## Status Gunung Api

### `GET /api/v1/volcanoes`
Daftar gunung api dari DB lokal.

### `GET /api/v1/volcanoes/{code}/status` *(Envelope, fail-closed)*
Status resmi gunung api untuk frontend v1.

**Path param**
- `code` (string): kode gunung, contoh `SMR`

### `GET /api/status` *(Kontrak Panduan)*
Daftar status semua gunung (format kontrak panduan).

### `GET /api/status/{code}` *(Kontrak Panduan)*
Status satu gunung (format kontrak panduan), termasuk metadata `mode_beku` jika berlaku.

---

## Laporan VAR (Volcano Activity Report)

### `GET /api/v1/volcanoes/{code}/reports`
Arsip laporan VAR per gunung (paginasi + filter tanggal).

**Query params**
| Param | Tipe | Wajib | Default | Keterangan |
|---|---|:---:|---:|---|
| `from` | `YYYY-MM-DD` | Tidak | - | Tanggal awal |
| `to` | `YYYY-MM-DD` | Tidak | - | Tanggal akhir |
| `page` | int | Tidak | `1` | Halaman (mulai 1) |
| `limit` | int | Tidak | `20` | Maks `100` |

### `GET /api/v1/reports/{noticenumber}`
Detail laporan VAR (teks MAGMA apa adanya).

**Catatan:** teks laporan berada di `data.kutipan` (verbatim), bukan diparafrase.

### `GET /api/rekomendasi/{code}`
Riwayat/versi rekomendasi (turunan dari arsip VAR) untuk kebutuhan tampilan perubahan rekomendasi.

### `GET /api/rekomendasi/{code}/terkini.json`
Rekomendasi terbaru (turunan) + disclaimer.

---

## Wilayah & Gerakan Tanah

### `GET /api/v1/regions/provinces`
Daftar provinsi (dari data wilayah yang sudah di-ingest).

### `GET /api/v1/regions/cities?province_id=...`
Daftar kab/kota, opsional filter provinsi.

**Query params**
- `province_id` (opsional)

### `GET /api/v1/ground-movements`
Daftar kejadian/kajian gerakan tanah (ringkas) dengan filter sederhana.

**Query params**
| Param | Tipe | Keterangan |
|---|---|---|
| `city_id` | string | Filter kab/kota |
| `from` | `YYYY-MM-DD` | Tanggal awal |
| `to` | `YYYY-MM-DD` | Tanggal akhir |
| `page` | int | Halaman |
| `limit` | int | Maks 100 |

### `GET /api/v1/ground-movements/{id}`
Detail gerakan tanah + rekomendasi (verbatim/tersimpan).

### `GET /api/v1/kabupaten/{city_id}/kajian`
Ringkasan kajian per kabupaten: mapping gunung terkait + rekomendasi gunung api terbaru + daftar gerakan tanah.

### `GET /api/kajian-sekitar?lat=&lon=&radius_km=`
Kajian gerakan tanah di sekitar titik (berdasarkan data lokal yang tersedia).

### `GET /api/desa?q=...`
Pencarian wilayah/desa (sesuai data region yang tersedia di DB).

---

## Rekomendasi / Parser / Kasus Mirip (Turunan)

> [!NOTE]
> Endpoint di bagian ini bersifat **turunan Lensa** (bukan label resmi PVMBG).  
> Frontend wajib menampilkan label "Informasi turunan Lensa".

### `GET /api/v1/recommendations`
Kategori rekomendasi berbasis aturan kata kunci (P2/Q2).

**Query params**
- `kategori` (opsional)
- `code` (opsional)
- `limit` (default 50, max 200)

### `GET /api/v1/reports/{noticenumber}/quakes`
Hasil parser gempa dari laporan VAR (turunan). Teks asli tetap tersedia di endpoint detail laporan.

### `GET /api/v1/reports/{noticenumber}/similar`
Kasus mirip untuk laporan (placeholder aman; akan kosong sampai model/data turunan siap).

### `GET /api/kasus-mirip/{id_kajian}`
Kasus mirip berbasis kajian (placeholder aman).

---

## Peta / WMS Proxy

### `GET /api/peta/wms`
Proxy WMS ke endpoint publik MAGMA (supaya frontend tidak call MAGMA langsung).

**Whitelist request WMS**
- `GetMap`
- `GetFeatureInfo`
- `GetLegendGraphic`

> [!TIP]
> Gunakan endpoint ini sebagai URL WMS di frontend (Leaflet/MapLibre), bukan URL MAGMA langsung.

---

## Lembar Desa

### `POST /api/lembar-desa/titik`
Membuat payload lembar ringkas untuk titik koordinat (zona resmi + kajian sekitar).

**Body**
```json
{
  "lat": -7.4,
  "lon": 107.85,
  "nama": "Titik contoh",
  "radius_km": 10
}
```

**Privasi:** koordinat hanya dipakai untuk menghitung respons, **tidak disimpan**.

### `POST /api/cek-titik` (juga tersedia `GET`)
Cek titik terhadap data/zona yang tersedia (kontrak panduan).  
Body GET/POST: `lat`, `lon`.

### `POST /api/zona-resmi` (juga tersedia `GET`)
Ambil info zona resmi pada titik.  
Body GET/POST: `lat`, `lon`.

---

## Feed

### `GET /feed/perubahan-rekomendasi.atom`
Feed Atom untuk perubahan rekomendasi (ringkas, dapat dipakai untuk monitoring).

Alias:
- `GET /api/feed/perubahan-rekomendasi.atom`
- `GET /api/rekomendasi-feed/perubahan.atom`

---

## Contoh Respons

### Contoh sukses (Envelope v1) — Status tersedia

```json
{
  "data": {
    "code": "SMR",
    "status": "available",
    "level": 2,
    "nama_level": "Waspada",
    "tanggal": "2026-12-12"
  },
  "sumber": {
    "url": "https://vsi.esdm.go.id/data/api/v2/volcano/list/status",
    "diambil_pada": "2026-12-12T06:47:25.928364+00:00",
    "umur_detik": 0
  },
  "stale": false,
  "catatan_lensa": null
}
```

### Contoh sukses (Kontrak Panduan) — Status

```json
{
  "code": "SMR",
  "status": "available",
  "level": 2,
  "nama_level": "Waspada",
  "tanggal": "2026-12-12",
  "waktu_berlaku": "2026-12-12",
  "sumber": "https://vsi.esdm.go.id/data/api/v2/volcano/list/status",
  "diterbitkan": "2026-12-12",
  "diambil": "2026-12-12T06:47:25.928364+00:00",
  "kedaluwarsa": false,
  "turunan": false,
  "catatan": null,
  "mode_beku": false,
  "mode_beku_label": null
}
```

### Contoh sukses (Envelope v1) — Detail laporan VAR

```json
{
  "data": {
    "noticenumber": "202612120600",
    "code": "SMR",
    "tanggal": "2026-12-12",
    "periode": "00:00-06:00",
    "jenis_laporan": "6 Jam",
    "dibuat_oleh": "Petugas Pos",
    "status_level": 2,
    "kutipan": {
      "visual": { "deskripsi": "Teramati asap kawah berwarna putih." },
      "klimatologi": { "deskripsi": "Cerah." },
      "gempa": { "deskripsi": ["1 kali gempa Hembusan dengan amplitudo 2 mm."] },
      "rekomendasi": "Jangan mendekati kawah dalam radius 5 km."
    },
    "share_url": "https://magma.esdm.go.id/v1/gunung-api/laporan/123"
  },
  "sumber": {
    "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/SMR",
    "diambil_pada": "2026-12-12T06:47:25.928364+00:00",
    "umur_detik": 0
  },
  "stale": false,
  "catatan_lensa": null
}
```

### Contoh error

```json
{
  "error": {
    "code": "parameter_tidak_valid",
    "message": "Parameter permintaan tidak valid."
  }
}
```

---

## Kode Error

| HTTP | `error.code` | Kapan muncul | Aksi frontend |
|---:|---|---|---|
| 400 | `parameter_tidak_valid` | Query/body/path tidak valid | Tampilkan pesan input tidak valid |
| 404 | `tidak_ditemukan` | Data/endpoint tidak ada | Tampilkan "data tidak ditemukan" |
| 429 | `terlalu_banyak_permintaan` | Rate limit API Lensa | Retry setelah `Retry-After` |
| 503 | `data_belum_tersedia` | Data belum di-ingest / sumber belum siap | Tampilkan state "belum tersedia" + waktu cek |
| 500 | `kesalahan_server` | Error internal | Tampilkan pesan umum, jangan tampilkan detail teknis |

---

## Panduan Frontend

### Wajib
- Jangan panggil MAGMA API langsung dari frontend.
- Selalu tampilkan **sumber** dan **waktu ambil/terbit**.
- Tampilkan teks MAGMA sebagai **kutipan/verbatim**.
- Jika status `unavailable` / `kedaluwarsa`, tampilkan pesan netral (bukan level).
- Tampilkan disclaimer: **"Bukan kanal peringatan resmi PVMBG"**.

### Disarankan
- Bedakan label **"Data resmi (kutipan MAGMA)"** vs **"Informasi turunan Lensa"**.
- Tampilkan badge `stale/kedaluwarsa` bila `true`.
- Untuk peta, gunakan proxy `/api/peta/wms`.
- Handle `429` dengan backoff (lihat `Retry-After`).

---

## Operasional & Keamanan

### Operasional
- Ingest berjalan sebagai proses terpisah (`lensa.app.ingest.jobs`).
- DB SQLite pakai mode **WAL** (bisa dibaca saat ingest menulis).
- Token MAGMA di-reuse (file `.token.json` / env `MAGMA_TOKEN`) untuk menghindari login berulang.

### Batas & Guard (MAGMA)
- Login: **1 sukses/jam**, **3 gagal/jam** (local guard)
- Request: **40/menit**
- Kuota harian: **5000** (batas internal **4500**)

### Keamanan
- Jangan commit `.env` / token.
- Jangan log `secret_key`, token, atau URL login ber-query rahasia.
- Jangan expose endpoint proxy yang memicu call MAGMA dari request publik.

---

## Resource Terkait

- `docs/KONTRAK_API_BACKEND.md` — kontrak ringkas untuk frontend
- `docs/ENDPOINTS.md` — daftar endpoint singkat
- `docs/BACKEND_ARCHITECTURE.md` — arsitektur backend
- `docs/RUNBOOK.md` — cara jalanin/operasi
- `docs/SECURITY.md` — catatan keamanan
- `docs/postman_collection.json` — Postman collection
- `docs/openapi.json` — OpenAPI export
