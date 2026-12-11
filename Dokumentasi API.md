# MAGMA OPEN API v2 — Referensi Ringkas untuk Asisten AI

> Konteks: proyek **Lensa MAGMA** (MAGMA API Hackathon 2026). Dokumen ini merangkum dokumentasi resmi Postman "MAGMA OPEN API V2" (https://documenter.getpostman.com/view/8106830/2sBY4Mu1rW) dan jawaban panitia, dicek 11 Des 2026.
> Bagian bertanda **⚠ verifikasi** belum dicek langsung dari contoh respons; pastikan dengan respons asli sebelum dipakai.

---

## 0. Aturan wajib untuk kode yang kamu tulis

1. **Semua panggilan ke MAGMA API dilakukan dari server (backend).** Jangan pernah menaruh `app_id`, `secret_key`, atau token di kode frontend, repo, atau log.
2. Kredensial dibaca dari environment variable (`MAGMA_APP_ID`, `MAGMA_SECRET_KEY`). Sediakan `.env.example` tanpa nilai asli. `.env` masuk `.gitignore`.
3. **Login sekali, simpan token, pakai ulang.** Jangan login sebelum setiap panggilan.
4. **Wajib cache.** Jangan polling lebih cepat dari 3 detik. Hormati batas pemakaian (bagian 2).
5. Hanya panggil endpoint yang tercantum di dokumen ini (= dokumentasi resmi). Dilarang scanning, fuzzing, brute force.
6. **Status dan tingkat aktivitas gunung api ditampilkan persis seperti dari API.** Dilarang mengubah, menafsirkan ulang, atau memprediksi status. Data potensi/kerentanan (KRB, ZKGT, prakiraan) juga tidak boleh dimodelkan ulang.
7. Setiap tampilan data bencana wajib memuat: **"Sumber: MAGMA Indonesia, PVMBG"**, **waktu terbit/pembaruan**, dan **"Aplikasi ini bukan kanal peringatan resmi PVMBG"**. Data cache yang kedaluwarsa tidak boleh tampil sebagai data terkini.
8. Informasi turunan (hasil ekstraksi, kategori, kasus mirip) diberi label **"Informasi turunan Lensa, bukan informasi resmi PVMBG"**.
9. Teks dari API selalu di-escape sebelum dirender (anti-XSS).

---

## 1. Base URL dan autentikasi

**Base URL:** `https://vsi.esdm.go.id/data` (dikonfirmasi panitia)

### Login
```
POST {BASE}/api/login/stakeholder?app_id={APP_ID}&secret_key={SECRET_KEY}
```
- `app_id` (UUID) dan `secret_key` dikirim sebagai **query parameter**. Request tidak memakai body.
- Kredensial `app_id` + `secret_key` dari PVMBG, bukan username/password.

**Respons 200:**
```json
{
  "token": "<bearer token>",
  "type": "Bearer",
  "days_remaining": 0,
  "expired_at": "YYYY-MM-DD"
}
```
- Token berlaku sampai akhir hari `expired_at` (00:00 UTC = 07:00 WIB hari berikutnya), atau sampai app_id dinonaktifkan/dicabut (401). App_id nonaktif/kedaluwarsa ditolak (403).
- **Batas login:** 1 login berhasil per jam per app_id (lebih dari itu → 429 "Login limit reached; reuse your existing token"). Percobaan gagal maksimal 10 per jam; setelah itu ditolak sampai `Retry-After` habis, walaupun secret_key benar.
- Respons error: 401 `{ "message": ... }` (kredensial salah), 429 `{ "message": ... }`.

**Semua endpoint `/api/v2/*`:** kirim header
```
Authorization: Bearer {token}
```
Endpoint `/api/public/*` (Geospatial dan CAP) **tidak butuh token**; server mengabaikan token di sana.

> Catatan: akses API hanya diberikan selama event. Setelah masa pengembangan, kredensial bisa nonaktif (kecuali finalis). Aplikasi harus punya mode snapshot beku berlabel "Data per [waktu]; akses API kompetisi telah berakhir".

---

## 2. Batas pemakaian

| Batas | Nilai |
|---|---|
| Per menit (semua `/api/v2`, per app_id, bukan per IP) | 60 permintaan |
| Per hari (reset 00:00 UTC = 07:00 WIB) | 5.000 permintaan |
| Login | 1 berhasil per jam; 10 gagal per jam |
| Polling | Tidak boleh lebih cepat dari 3 detik |

Melebihi batas → **HTTP 429** dengan header `Retry-After` (detik) dan `X-RateLimit-Limit`. Permintaan yang ditolak tidak dihitung. **Tunggu sesuai `Retry-After`, jangan retry dalam loop.**

Rekomendasi implementasi: pembatas internal 40/menit, penghitung kuota harian, satu gerbang API untuk semua modul, dan satu proses yang memegang token (CI/test tidak login sendiri).

---

## 3. Status gunung api

| Endpoint | Keterangan |
|---|---|
| `GET /api/v2/volcano/list` | Daftar gunung api aktif. **Array JSON polos** (tanpa wrapper, tanpa paginasi) |
| `GET /api/v2/volcano/list/status` | Ringkasan jumlah gunung per tingkat aktivitas |
| `GET /api/v2/volcano/list/status-date` | Tingkat aktivitas + tanggal berlaku per gunung |
| `GET /api/v2/home/esdm` | Highlights |
| `GET /api/v2/press-release`, `/api/v2/press-release/{route}` | Laporan khusus |

**`/volcano/list` — field per item:**
`ga_code` (kode gunung, dipakai di endpoint VAR), `smithsonian_id`, `ga_nama_gapi`, `ga_kab_gapi`, `ga_prov_gapi`, `ga_koter_gapi`, `ga_elev_gapi`, `ga_lon_gapi`, `ga_lat_gapi`, `ga_status` (angka level), `has_vona`, `url`, `since`.

**`/volcano/list/status-date` — bentuk:**
```json
{
  "url": "...",
  "latest": [
    {
      "level": 3,
      "status": "Level III (Siaga)",
      "jumlah": 3,
      "daftar_gunungapi": [ { "name": "Semeru", "date": "..." } ]
    }
  ]
}
```
- `daftar_gunungapi` berisi **nama**, bukan kode. Untuk menggabungkan dengan `/volcano/list`, cocokkan `name` dengan `ga_nama_gapi`. ⚠ verifikasi format nama dan tanggal.
- Teks status (`"Level III (Siaga)"`) ditampilkan **persis** dari field `status`. Jangan membuat label sendiri dari angka.

---

## 4. Laporan aktivitas gunung api (VAR)

| Endpoint | Parameter | Keterangan |
|---|---|---|
| `GET /api/v2/volcano/var` | — | Daftar laporan terbaru (array item VAR) |
| `GET /api/v2/volcano/var/{code}` | `page` (int, default 1) | Laporan per gunung, berpaginasi (`data`, `links`, `meta`) |
| `GET /api/v2/volcano/var/{code}/{noticenumber}` | — | Satu laporan |
| `GET /api/v2/volcano/var/filter` | `code` (wajib), `start_date` (YYYY-MM-DD, ≥ 2015-05-01, ≤ hari ini), `end_date` (≥ start_date, ≤ hari ini), `page` | Cari laporan dalam rentang tanggal. **Maksimal 15 laporan per halaman**. Paginasi gaya Laravel: `data`, `current_page`, `last_page`, `per_page`, `total`, `next_page_url`, ... |

**Bentuk satu item VAR:**
```json
{
  "gunung_api": {
    "code": "SMR",
    "nama": "Semeru",
    "deskripsi": "...",
    "status": 3,
    "koordinat": { "latitude": -8.108, "longitude": 112.92 },
    "elevation": 3676
  },
  "laporan_terakhir": {
    "noticenumber": "202607141200",
    "tanggal": "2026-07-14",
    "dibuat_oleh": "...",
    "visual": { "deskripsi": "...", "lainnya": "...", "foto": "<url>" },
    "klimatologi": { "deskripsi": "..." },
    "gempa": {
      "deskripsi": [
        "4 kali gempa Hembusan dengan amplitudo 7.0-19.0 mm dan lama gempa 25.0-47.0 detik. ",
        "1 kali gempa Tremor Menerus dengan amplitudo 1.0-18.0 mm, dominan 3.0 mm. "
      ],
      "grafik": ""
    },
    "rekomendasi": "Masyarakat/pengunjung/wisatawan/pendaki tidak mendekati ... dalam radius 3 km dari kawah aktif."
  },
  "url": "<url>",
  "share": { "url": "...", "description": "...", "photo": "..." }
}
```
- Kode `"SMR"` di atas hanya ilustrasi ⚠; ambil kode asli dari `ga_code` di `/volcano/list`.
- `gempa.deskripsi` = **list kalimat teks** → diparse dengan `parse_var.py`.
- `rekomendasi` = **teks bebas** (bisa ~1.300 karakter) → sumber fitur Jejak Rekomendasi (versi, diff, ekstraksi field).
- `noticenumber` + `tanggal` dipakai sebagai jejak asal dan waktu terbit.

**Estimasi kuota:** 1 laporan per 6 jam per gunung ≈ 1.460/tahun ≈ 98 panggilan `var/filter` per gunung per tahun.

### Endpoint gunung api lain
| Endpoint | Keterangan |
|---|---|
| `GET /api/v2/volcano/ven`, `/ven/{id}`, `/ven/latest`, `/ven/filter` | Laporan letusan (VEN) |
| `GET /api/v2/volcano/vona`, `/vona/{uuid}`, `/vona/latest`, `/vona/filter` | VONA (penerbangan) |
| `GET /api/v2/volcano/visual`, `/visual/{id}/detail` | Pengamatan visual (CCTV) |
| `GET /api/v2/volcano/helicorder`, `/helicorder/{scnl}/detail` | Daftar dan render seismogram (helicorder) |

---

## 5. Gerakan tanah

| Endpoint | Parameter | Keterangan |
|---|---|---|
| `GET /api/v2/ground-movement` | `page` (default 1, **15 per halaman**) | Daftar tanggapan/kajian gerakan tanah. Bentuk: `data`, `links`, `meta` |
| `GET /api/v2/ground-movement/{id}` | — | Detail lengkap satu kajian |
| `GET /api/v2/ground-movement/latest` | — | Kajian terbaru |
| `GET /api/v2/ground-movement/filter` | Semua opsional, digabung dengan AND: `start_date`, `end_date` (YYYY-MM-DD, inklusif), `search` (pencocokan sebagian, tidak peka huruf besar, pada judul, penulis, sumber, nama lokasi, teks laporan), `province_id` (dari Daftar Provinsi), `city_id` (dari Daftar Kabupaten/Kota provinsi tsb.), `page` | Hasil berbentuk sama dengan daftar |

Contoh: `GET {BASE}/api/v2/ground-movement/filter?start_date=2026-01-01&end_date=2026-07-13&province_id=32&city_id=3273&search=longsor`

**Field item daftar/filter:**
`id`, `judul`, `pelapor`, `local_datetime`, `updated_at`, `time_zone`, `iso_datetime`, `latitude`, `longitude`, `provinsi`, `kabupaten_kota`, `kecamatan`, `kelurahan`, `deskripsi`, `kerentanan`, `rekomendasi`, `url`, `thumbnail`, `share`.
- Di daftar/filter, `deskripsi`, `kerentanan`, dan `rekomendasi` adalah **cuplikan teks polos** (HTML dibuang, dipotong 300 karakter). Teks lengkap ada di detail `/{id}`.

**Bentuk detail `/ground-movement/{id}`:**
```json
{
  "success": true,
  "data": {
    "laporan": {
      "id": "<uuid>",
      "peta": null,
      "pelapor": "...",
      "judul": "...",
      "local_date": "YYYY-MM-DD",
      "local_time": "HH:MM:SS",
      "local_datetime": "...",
      "time_zone": "WIB",
      "iso_datetime": "...",
      "updated_at": "...",
      "tingkat_kerentanan": [],
      "deskripsi": "<teks panjang, bisa ~12.000 karakter>",
      "foto_sosialisasi": "<url>",
      "foto_kejadian": ["<url>"]
    },
    "rekomendasi": ["<butir rekomendasi>", "..."],
    "share": { "url": "...", "description": "..." }
  }
}
```
⚠ verifikasi apakah `deskripsi` di detail masih mengandung HTML.

---

## 6. Gempa bumi dan tsunami (kajian geologi)

| Endpoint | Keterangan |
|---|---|
| `GET /api/v2/earthquake-tsunami` | Daftar kajian gempa |
| `GET /api/v2/earthquake-tsunami/{id}` | Detail: `id`, `judul`, `deskripsi`, `rekomendasi`, `date`, `local_datetime`, `time_zone`, `magnitude`, `kedalaman`, `latitude`, `longitude`, `lokasi`, `kota_terdekat`, `zone`, `intensitas`, ... |
| `GET /api/v2/earthquake-tsunami/latest` | Terbaru |
| `GET /api/v2/earthquake-tsunami/filter` | Cari (⚠ verifikasi parameter) |

---

## 7. Wilayah administratif (sampai kecamatan)

| Endpoint | Contoh |
|---|---|
| `GET /api/v2/area/provinces` | Daftar provinsi |
| `GET /api/v2/area/provinces/{province_id}/cities` | Contoh: `/api/v2/area/provinces/11/cities` |
| `GET /api/v2/area/cities/{city_id}/districts` | Contoh: `/api/v2/area/cities/1107/districts` |

- `province_id` dan `city_id` dari sini dipakai di `ground-movement/filter`.
- Tingkat desa: panitia mengizinkan kode wilayah Kemendagri dari sumber lain (cek lisensi dataset).

---

## 8. Dasbor

| Endpoint | Keterangan |
|---|---|
| `GET /api/v2/geohazard-dashboard/gunung-api` | Ringkasan tingkat aktivitas (data sama dengan status, untuk dasbor) |
| `GET /api/v2/geohazard-dashboard/rektek` | Rekomendasi teknis terbaru (`lapsus`, `gerakan-tanah`, `analisis-geologi`: `date`, `context`, `url`) |
| `GET /api/v2/geohazard-dashboard/statistics` | `{ "var": n, "ven": n, "vona": n }` |

---

## 9. Endpoint publik (tanpa token)

### 9.1 Geospatial
| Endpoint | Keterangan |
|---|---|
| `GET /api/public/geohazard/my-location` | Cek satu titik: KRB gunung api, zona gerakan tanah, KRB gempa, tsunami (⚠ verifikasi nama parameter koordinat) |
| `GET /api/public/geohazard/map-layer/wms` | WMS passthrough (GeoServer) |
| `GET /api/public/geohazard/map-layer/layers` | Workspaces & layers |

**WMS — aturan dari panitia:**
- Layanan aktif: **GetMap, GetFeatureInfo, GetLegendGraphic**. GetCapabilities ditolak (403).
- Nama layer **wajib** lengkap dengan workspace: `pmbgi:<nama_layer>`.
- **Jangan membuka URL WMS tanpa parameter** (memicu blokir firewall ESDM).
- Wajib cache; jangan menarik tile secara massal. Pola yang disetujui panitia: ~25 tile per layer di zoom 12, sekali sehari, untuk satu wilayah. Penyalahgunaan bisa membuat IP diblokir CSIRT ESDM.
- Tile/hasil yang disimpan wajib menampilkan "MAGMA Indonesia, PVMBG" + waktu pembaruan.

**Layer yang diizinkan (workspace `pmbgi`):**
| Layer | Isi |
|---|---|
| `pmbgi:KRB_GA_2023_KSP` | KRB gunung api |
| `pmbgi:ga_rek` | Peta Zona Rekomendasi Gunungapi |
| `pmbgi:zkgt_indonesia` | Zona Kerentanan Gerakan Tanah |
| `pmbgi:krb_gempa_bumi_indonesia` | KRB gempa bumi |
| `pmbgi:krb_tsunami_indonesia` | KRB tsunami |
| `pmbgi:peta_potensi_tsunami_indonesia` | Peta potensi tsunami |
| `pmbgi:prakiraan_{tahun}_{bulan}` | Prakiraan wilayah potensi gerakan tanah bulanan. Tahun 4 digit, bulan tanpa nol di depan (Desember 2026 → `prakiraan_2026_12`, Januari → `_1`) |

**Contoh permintaan (sudah diuji: GetLegendGraphic berhasil):**
```
# Legenda
{BASE}/api/public/geohazard/map-layer/wms?service=WMS&version=1.1.1&request=GetLegendGraphic&layer=pmbgi:zkgt_indonesia&format=image/png

# Gambar layer (area Garut)
{BASE}/api/public/geohazard/map-layer/wms?service=WMS&version=1.1.1&request=GetMap&layers=pmbgi:zkgt_indonesia&styles=&srs=EPSG:4326&bbox=107.4,-7.8,108.2,-6.9&width=512&height=576&format=image/png&transparent=true

# Atribut di satu titik (bbox kecil di sekitar titik, piksel tengah)
{BASE}/api/public/geohazard/map-layer/wms?service=WMS&version=1.1.1&request=GetFeatureInfo&layers=pmbgi:zkgt_indonesia&query_layers=pmbgi:zkgt_indonesia&styles=&srs=EPSG:4326&bbox=107.695,-7.475,107.705,-7.465&width=101&height=101&x=50&y=50&info_format=application/json
```
- WMS 1.1.1 + EPSG:4326: urutan bbox `minLon,minLat,maxLon,maxLat`.
- Kelas legenda ZKGT (dari GetLegendGraphic): Sangat Rendah, Rendah, Menengah, Tinggi, Alur Aliran Bahan Rombakan, Waduk, Danau/Situ, Danau Tapal Kuda, Danau.
- ⚠ verifikasi `info_format=application/json` (cadangan: `text/plain`) dan nama atribut kelas di respons GetFeatureInfo. Tampilkan atributnya **apa adanya**.

### 9.2 CAP (Common Alerting Protocol v1.2, XML)
| Endpoint | Keterangan | Cache publik |
|---|---|---|
| `GET /api/public/cap/feed` | Atom feed VONA + VEN terbaru; sumber nomor notice (VONA) dan UUID (VEN) | ~30 detik |
| `GET /api/public/cap/ven/{uuid}` | Satu VEN: `<instruction>` (rekomendasi) dan `<area><polygon>` (zona bahaya resmi) | 6 jam |
| `GET /api/public/cap/vona/{noticeNumber}` | Satu VONA | — |
| `GET /api/public/cap/vona/latest/{smithsonianId}` | VONA terbaru per gunung (pakai `smithsonian_id`, bukan kode PVMBG) | 30 detik |

- Koordinat `<polygon>` dan `<circle>` di CAP ditulis **"lat,lon"**. Tukar menjadi (lon, lat) sebelum dipakai di GeoJSON/Shapely.
- Lensa **tidak** menerbitkan ulang CAP; hanya membaca.

---

## 10. Pola kode yang disarankan (Python)

```python
# gateway.py — satu-satunya modul yang memanggil MAGMA API
import os, time, threading, httpx

BASE = "https://vsi.esdm.go.id/data"
ALLOWED_PREFIXES = (
    "/api/v2/volcano/", "/api/v2/ground-movement", "/api/v2/area/",
    "/api/v2/earthquake-tsunami", "/api/v2/geohazard-dashboard/",
    "/api/v2/home/esdm", "/api/v2/press-release",
)

class MagmaGateway:
    def __init__(self):
        self._token = None
        self._token_expiry_day = None
        self._last_login = 0.0
        self._lock = threading.Lock()
        self._calls = []          # timestamp panggilan untuk pembatas per menit
        self.client = httpx.Client(base_url=BASE, timeout=30)

    def _login(self):
        with self._lock:
            if self._token:
                return self._token
            if time.time() - self._last_login < 3600:
                raise RuntimeError("Login limit: tunggu, pakai token yang ada")
            r = self.client.post(
                "/api/login/stakeholder",
                params={"app_id": os.environ["MAGMA_APP_ID"],
                        "secret_key": os.environ["MAGMA_SECRET_KEY"]},
            )
            self._last_login = time.time()
            r.raise_for_status()
            data = r.json()
            self._token, self._token_expiry_day = data["token"], data["expired_at"]
            return self._token

    def _throttle(self, per_minute=40):
        now = time.time()
        self._calls = [t for t in self._calls if now - t < 60]
        if len(self._calls) >= per_minute:
            time.sleep(60 - (now - self._calls[0]))
        self._calls.append(time.time())

    def get(self, path, **params):
        if not path.startswith(ALLOWED_PREFIXES):
            raise ValueError(f"Endpoint tidak diizinkan: {path}")
        self._throttle()
        r = self.client.get(path, params=params,
                            headers={"Authorization": f"Bearer {self._login()}"})
        if r.status_code == 429:
            time.sleep(int(r.headers.get("Retry-After", "60")))
            return self.get(path, **params)   # satu kali coba ulang setelah menunggu
        if r.status_code == 401:
            self._token = None                # token dicabut/kedaluwarsa
        r.raise_for_status()
        return r.json()
```
Simpan setiap respons ke SQLite bersama `source_endpoint`, `params`, `fetched_at`, dan `raw_json`. Modul lain (parser, analisis, web) **hanya membaca dari database**, tidak memanggil API langsung.

---

## 11. Ringkasan jawaban panitia yang relevan

- Boleh punya backend dan database sendiri; yang penting data dari API MAGMA.
- API/data pihak ketiga boleh sebagai pelengkap, asal sesuai lisensi dan ketentuan penyedia (izin jadi tanggung jawab peserta).
- Informasi turunan boleh selama tidak mengubah informasi MAGMA.
- Data riwayat kejadian boleh dijadikan bahan model; data potensi/kerentanan tidak boleh diprediksi ulang. Prediksi dianggap mengubah interpretasi.
- OpenStreetMap boleh sebagai basemap.
- Komponen runtime harus open source (proprietary hanya jika ada alternatif open source + alasan).
- Git wajib; folder `.git` ikut dikumpulkan; commit sah mulai 6 Desember.
- Batas pengumpulan: **13 Desember 2026, 23.59 WIB**. Deploy sangat dianjurkan. Video demonstrasi singkat yang mudah dipahami orang awam.
