# Lensa MAGMA

Repositori ini berisi dua bagian yang dikerjakan bersama:

- **[Bagian 1 — Aplikasi (backend, frontend, deploy)](#bagian-1--aplikasi-backend-frontend-deploy)**: folder `backend/`, `frontend/`, `docker-compose.yml`.
- **[Bagian 2 — Data science (Lensa)](#bagian-2--data-science-lensa)**: folder `lensa/`, `gunungapi/`, `gerakantanah/`, `data/`, `tests/`.

Docker Compose menjalankan `backend`, `web` (frontend), dan `lensa` (API modul data science, port 8000).

---

# Bagian 1 — Aplikasi (backend, frontend, deploy)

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

## Suara pengguna

<!-- Isi dari docs/UJI_PENGGUNA.md. Hanya hasil uji sungguhan; jangan diisi dari perkiraan. -->

Per 13 Desember 2026 belum ada uji dengan pengguna sasaran (BPBD, perangkat desa, pengelola pendakian). Naskah uji 10 menit, pesan ajakan, dan lembar hasilnya ada di [`docs/UJI_PENGGUNA.md`](docs/UJI_PENGGUNA.md).

## Jalur adopsi

Lensa tidak menggantikan kanal PVMBG. Lensa memakai data yang sama dan dapat diambil alih atau dihubungkan ke sistem yang sudah ada.

| Waktu | Langkah | Siapa |
|---|---|---|
| 30 hari | Uji coba dengan satu BPBD kabupaten (misalnya Garut, yang punya 18 kajian gerakan tanah): Lembar Desa dicetak untuk desa yang sedang dikaji relokasinya, masukan dicatat | Tim + BPBD |
| 60 hari | Pengelola pendakian berlangganan feed Atom "perubahan rekomendasi" atau memakai Cek SOP sebelum memperbarui SOP jalur | Tim + pengelola jalur |
| 90 hari | Usulan ke PVMBG: menyimpan riwayat versi rekomendasi dan field terstruktur (jarak, sektor, sungai, sasaran) langsung di API MAGMA ([`docs/SCHEMA_PROPOSAL.md`](docs/SCHEMA_PROPOSAL.md)), supaya aplikasi lain bisa memakainya | Tim + PVMBG |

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
Data & lisensi: [`docs/DATA.md`](docs/DATA.md). Komponen perangkat lunak (nama, versi, sumber, lisensi): [`docs/KOMPONEN.md`](docs/KOMPONEN.md). Hasil pemindaian kerentanan dependensi: [`docs/AUDIT_DEPENDENSI.md`](docs/AUDIT_DEPENDENSI.md). Penggunaan asisten AI: [`AI_USAGE.md`](AI_USAGE.md).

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

Yang dipakai aplikasi web adalah `backend/` (FastAPI, port 8787) dan `frontend/` (React, disajikan
Caddy). Modul `lensa/` (port 8000) adalah alat tim data; web tidak memanggilnya.

```bash
cp .env.example .env      # MAGMA_APP_ID, MAGMA_SECRET_KEY, PUBLIC_BASE_URL, SITE_ADDRESS
# salin juga folder data/ (berisi data/snapshot.sqlite dari tim data); folder ini tidak ada di git
docker compose -f docker-compose.prod.yml up -d --build    # publik: HTTPS otomatis di SITE_ADDRESS
docker compose up -d --build                               # lokal: http://localhost
```

- Saat start, backend mengisi tabel kajian, desa, dan fasilitas yang masih kosong dari
  `data/snapshot.sqlite`. Untuk menimpa ulang: `python scripts/import_snapshot.py`.
- Jejak, Lembar Perubahan, dan Cek SOP membaca riwayat versi rekomendasi dari arsip yang sama.
- Tombol "Pakai lokasi saya" butuh HTTPS; Caddy mengizinkan geolokasi untuk halaman Lensa sendiri.
- QR di lembar cetak dibuat dari alamat yang sedang dibuka di browser, jadi selalu mengarah ke
  domain deploy.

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

---

# Bagian 2 — Data science (Lensa)

**Ingatan per kabupaten atas kajian dan rekomendasi resmi PVMBG, dari MAGMA API.**

MAGMA API Hackathon 2026 · PVMBG – Badan Geologi · Repo: [github.com/Dani461-dev/Magma-ESDM](https://github.com/Dani461-dev/Magma-ESDM)

> Lensa bukan kanal peringatan resmi PVMBG. Lensa tidak memprediksi bencana, tidak membuat status sendiri, dan tidak menulis ulang rekomendasi. Semua informasi resmi dikutip apa adanya, lengkap dengan sumber dan waktu terbit.

---

## Masalah

PVMBG sudah mengirim status dan rekomendasi ke daerah lewat surat, telepon, SMS, dan grup WhatsApp. Masalahnya muncul **setelah** informasi itu sampai:

- Kajian lama tersimpan sebagai laporan panjang yang terpisah-pisah, sehingga sulit **ditemukan kembali**.
- Rekomendasi berubah dari waktu ke waktu (radius, sektor, sungai), dan perubahannya sulit **dibandingkan**.
- Laporan ditulis dalam bahasa teknis. Angka gempa, misalnya, ditulis sebagai kalimat panjang yang sulit **dipakai** saat keputusan harus diambil.

Pengguna utama Lensa adalah staf BPBD kabupaten. Pengguna kedua adalah perangkat desa dan relawan.

## Fitur

| Fitur | Isi | Status |
|---|---|---|
| **Kartu gunung api** | Kalimat gempa asli dari laporan PVMBG terbaru, penjelasan istilah, dan rekomendasi PVMBG apa adanya | Data selesai · tampilan oleh D |
| **Riwayat perubahan rekomendasi** | Setiap versi teks rekomendasi, perubahan jarak/arah/sungai yang disorot, dan penanda teks yang berganti-ganti | Data selesai · tampilan oleh D |
| **Rekomendasi terstruktur** | Jarak dari rekomendasi beserta bentuk wilayahnya (radius, sektoral, sempadan sungai) dan maknanya (larangan, potensi bahaya, pembolehan), serta pihak yang disapa; butir yang tidak yakin disembunyikan | Data selesai · tampilan oleh D |
| **Feed rekomendasi** | `terkini.json` per gunung dan feed Atom perubahan rekomendasi, berisi teks asli, field terstruktur, sumber, waktu, dan label turunan; dibaca sistem lain, bukan notifikasi (lihat [docs/FEED.md](docs/FEED.md)) | Isi selesai · endpoint oleh A · halaman oleh D |
| **Jejak Rekomendasi tujuh gunung** | Riwayat versi rekomendasi dan perubahan jarak/arah/sungai untuk Semeru, Merapi, Marapi, Awu, Ili Lewotolok, Guntur, dan Papandayan, dengan batas arsip yang selalu terlihat | Data dan ringkasan selesai · halaman oleh D |
| **Cek titik** | Satu koordinat dicek terhadap peta resmi PVMBG (Zona Kerentanan Gerakan Tanah, KRB Gunung Api, Zona Rekomendasi), dengan atribut ditampilkan apa adanya | Selesai (modul); sudah menyertakan rekomendasi gunung dalam 50 km, menunggu disambungkan oleh A |
| **Kajian gerakan tanah** | 214 kajian PVMBG: wilayah dinormalisasi, tanda lahan relokasi, kajian terdekat dari satu titik, zona resmi (ZKGT + prakiraan bulan berjalan), dan sebaran per kabupaten | Data dan fungsi selesai (B) · endpoint oleh A |
| **Kasus mirip** | Tiga kajian dari kabupaten lain dengan kejadian serupa, rekomendasi PVMBG apa adanya (BM25 vs e5) | Kode selesai · presisi@3 diukur dua penilai: BM25 0,69 dan e5 0,76 pada 15 kueri, selang tumpang tindih sehingga setara |
| **Gazetir desa** | Pencarian desa dengan kode wilayah Kemendagri (83.762 desa) | Nama dan kode selesai · titik acuan 255 dari 442 desa Garut dari OpenStreetMap (B) |
| **Kategori tindakan** | Jenis tindakan yang paling sering diminta PVMBG per kabupaten, dihitung per butir rekomendasi (x dari N), berlabel kategori bantu | Kode dan uji selesai · label ganda 45 butir: kappa 0,92 atas keputusan biner (lihat batasan di docs/EVALUATION.md §9c) |
| **Status resmi + uji kesesuaian** | Satu fungsi status yang selalu sama dengan MAGMA, gagal-tertutup | Dikerjakan A |
| **Halaman web, lembar cetak** | FastAPI + Jinja2 | Dikerjakan D |

Contoh keluaran kartu, dari data asli 11 Des 2026:

```
Gunung Semeru — [status resmi dari MAGMA]
Laporan 6 Jam 2026-12-11 pukul 12:00-18:00 WIB

Yang diminta PVMBG (kutipan asli):
1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan,
   sejauh 13 km dari puncak (pusat erupsi). ...

Jarak dalam rekomendasi (informasi turunan Lensa):
  13 km  sektoral (sektor tenggara, sepanjang Besuk Kobokan)
  500 m  dari tepi sungai (sempadan Besuk Kobokan)
  17 km  jangkauan bahaya
  5 km   radius dari kawah/puncak

Kegempaan (kutipan asli laporan):
- 29 kali gempa Letusan/Erupsi dengan amplitudo 11.0-25.0 mm, dan lama gempa 64.0-137.0 detik.
  Letusan/Erupsi: Getaran yang tercatat saat gunung melontarkan material (abu, batu, gas) dari kawah.

Informasi turunan Lensa, bukan informasi resmi PVMBG.
Sumber: MAGMA Indonesia, PVMBG · Aplikasi ini bukan kanal peringatan resmi PVMBG.
```

## Cara kerja

```
MAGMA API ──► lensa/gateway.py  (satu pintu: token dipakai ulang, ≤40 permintaan/menit,
                 │                 kuota harian, cache SQLite, daftar endpoint yang diizinkan)
                 ▼
          data/snapshot.sqlite   (respons mentah + endpoint + waktu ambil)
                 │
   ┌─────────────┼──────────────────────┬──────────────────────┐
   ▼             ▼                      ▼                      ▼
 parse_var   rekomendasi_versi     gerakantanah/kajian    lensa/cek_titik,
 + glosarium (versi teks, diff)    (wilayah, relokasi,    gerakantanah/lokasi
   │             │                  rekomendasi)          (WMS GetFeatureInfo,
   ▼             ▼                      │                  atribut apa adanya)
 build_kartu  ekstraksi_rekomendasi     ▼
   │          (jarak + bentuk + makna,     tabel kajian → kajian_sekitar(), sebaran_kabupaten()
   ▼           sasaran)
 gunung_kartu, rekomendasi_versi(_unik), rekomendasi_field
```

Prinsip yang dijaga di kode dan diuji otomatis:
- **Kutipan apa adanya.** Rekomendasi dan atribut peta tidak diubah. Penjelasan buatan Lensa selalu diberi label.
- **Gagal-aman.** Kalau parser tidak yakin, yang tampil adalah kalimat aslinya. Kalau API tidak dapat dihubungi, yang tampil "belum dapat diperiksa", bukan "tidak ada zona".
- **Status hanya dari satu sumber.** Angka level yang terselip di data lain, misalnya di layer peta, tidak pernah ditampilkan.
- **Tanpa kata penilaian.** Teks buatan Lensa tidak memakai kata seperti "aman", "tinggi", "meningkat", atau "prediksi".

## Pemanfaatan MAGMA API

| Endpoint | Dipakai untuk |
|---|---|
| `POST /api/login/stakeholder` | Token, sekali per hari dan dipakai ulang |
| `GET /api/v2/volcano/list`, `/list/status-date` | Daftar gunung dan status resmi |
| `GET /api/v2/volcano/var/{code}`, `/var/filter` | Arsip laporan aktivitas: kalimat gempa, rekomendasi, status historis |
| `GET /api/v2/volcano/ven/latest` | Laporan letusan terbaru |
| `GET /api/v2/ground-movement`, `/{id}` | 214 kajian gerakan tanah beserta detailnya |
| `GET /api/v2/area/provinces`, `/cities`, `/districts` | Kode wilayah untuk filter |
| `GET /api/public/cap/feed`, `/cap/ven/{uuid}` | Deteksi laporan letusan baru, instruksi, dan poligon zona |
| `GET /api/public/geohazard/map-layer/wms` (GetFeatureInfo) | Cek titik terhadap ZKGT, prakiraan gerakan tanah bulanan, KRB GA, dan Zona Rekomendasi |

Temuan dari pemakaian API dan usulan field terstruktur untuk PVMBG ada di [docs/SCHEMA_PROPOSAL.md](docs/SCHEMA_PROPOSAL.md). Contohnya, tanggal mulai berlakunya status belum tersedia di API, dan angka gempa hanya ada dalam bentuk kalimat.

## Akurasi

Rincian dan batasannya ada di [docs/EVALUATION.md](docs/EVALUATION.md).

| Yang diuji | Data | Hasil (set uji beku, dijalankan sekali) |
|---|---|---|
| Parser kalimat gempa | 150 kalimat dari 6 gunung, 2016–2026 (50 pengembangan + 100 uji) | 100 dari 100 kalimat benar di semua kolom; 0 salah baca diam-diam |
| Parser pada seluruh arsip | 13.000 kalimat unik | 0 kalimat tidak terbaca; tidak ada jenis gempa baru |
| Ekstraksi jarak/arah/sungai | 32 teks rekomendasi (uji: 17 teks dari 3 gunung yang tidak dipakai saat menyetel) | 16 dari 17 teks tepat |
| Bentuk + makna jarak | 84 butir pengembangan dari 32 teks; uji beku 32 butir dari 24 teks dan 23 gunung baru | 32 dari 32 benar di uji beku (CI 95% 89–100%). Uji ini mudah (25 butir `radius`+`larangan`); pola sektor-per-sungai Merapi hanya diuji di set pengembangan |
| Sasaran rekomendasi | 32 teks pengembangan + 24 teks uji | 87 dari 87 benar di set uji |

Label dibuat dengan bantuan AI dan sedang ditinjau tim (lihat [AI_USAGE.md](AI_USAGE.md)).

## Teknologi

Python 3.11 · httpx · SQLite · defusedxml · python-dotenv · pytest · GitHub Actions.
Direncanakan untuk tampilan: FastAPI, Jinja2, MapLibre + OpenFreeMap, Docker.
AI tidak dipakai saat aplikasi berjalan.

## Instalasi

```bash
git clone https://github.com/Dani461-dev/Magma-ESDM.git
cd Magma-ESDM
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

Buat `.env` di folder utama. Kredensial dari panitia hanya dipegang peran A dan **jangan pernah di-commit**:

```
MAGMA_APP_ID=...
MAGMA_SECRET_KEY=...
```

## Menjalankan

```bash
# Uji (tanpa jaringan, tanpa .env)
python -m pytest tests -q

# Tarik data (ter-cache; aman dijalankan ulang)
python -m gunungapi.pull_var arsip SMR 2024-07-01
python -m gunungapi.pull_var arsip GUN 2025-12-01
python -m gunungapi.pull_var arsip PAP 2025-12-01
python -m gerakantanah.pull_gt

# Bangun tabel kartu dan riwayat rekomendasi
python -m gunungapi.build_kartu
python -m gunungapi.rekomendasi_versi SMR GUN PAP
python -m gunungapi.ekstraksi_rekomendasi
python -m gerakantanah.kajian

# Cek titik
python -m lensa.cek_titik -8.15 112.95
python -m gerakantanah.lokasi -7.40 107.85 25

# Evaluasi
python -m gunungapi.evaluate
python -m gunungapi.evaluate_entitas
python -m gunungapi.evaluate_konteks semua
python -m gunungapi.audit_arsip
```

## Struktur folder

```
lensa/          gerbang API, cek titik, feed CAP
gunungapi/      parser, kartu gunung, riwayat dan ekstraksi rekomendasi, evaluasi (README: kontrak data)
gerakantanah/   tabel kajian, kajian_sekitar, zona_resmi, sebaran per kabupaten
tests/          285 uji + fixture respons asli MAGMA
data/labels/    label manual dan hash set uji beku
data/evaluation.json   angka evaluasi
docs/           EVALUATION.md, DATA.md (gerakan tanah), SCHEMA_PROPOSAL.md
scripts/        penarik dan peringkas sampel awal
```

## Atribusi dan batasan

- Data: **MAGMA Indonesia, PVMBG – Badan Geologi**, melalui MAGMA API (akses hackathon).
- Aplikasi ini tidak memakai logo PVMBG, Badan Geologi, atau ESDM.
- Penjelasan istilah gempa ditulis oleh tim Lensa dan **belum** berupa kutipan glosarium resmi, karena glosarium MAGMA tidak dapat diakses saat pengembangan. Setiap penjelasan diberi label "perlu verifikasi".
- Arsip laporan aktivitas di API untuk gunung yang dipakai Lensa baru tersedia mulai 2016–2021. Statistik dihitung hanya dari arsip yang berhasil ditarik, dan jendelanya selalu disebutkan.
- Ketiadaan kajian atau zona di Lensa **tidak berarti tidak ada bahaya**.

## Tim

| Peran | Fokus |
|---|---|
| A — API & Infrastruktur | Gerbang API, status resmi, keamanan, deploy |
| B — Data Science Gunung Api | Parser, kartu gunung, riwayat rekomendasi, cek titik, feed |
| C — Data Science Gerakan Tanah | Buku besar kajian, kategori rekomendasi, pencarian |
| D — Produk | Halaman web, uji pengguna, video |

Penggunaan asisten AI dicatat di [AI_USAGE.md](AI_USAGE.md).
