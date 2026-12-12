# Lensa MAGMA — API Lensa (Peran A)

Base URL saat dev: `http://localhost:8787`. Dokumentasi interaktif: `/docs`.

Semua respons data bencana memuat `meta` dengan kunci kontrak v3.5:
`sumber`, `diterbitkan`, `diambil`, `kedaluwarsa`, `turunan`, `disclaimer`
(ditambah alias lama `source/fetchedAt/isStale/derived` untuk kompatibilitas).

## Status resmi

| Endpoint | Keterangan |
|---|---|
| `GET /api/status` | Semua gunung + ringkasan level + `mode` (live/cache/beku) + `terverifikasi` |
| `GET /api/status/{kode}` | Satu gunung |
| `GET /api/kesesuaian` | Uji kesesuaian status "N/N cocok" + waktu |
| `GET /api/kata-terlarang` | Uji kata terlarang pada teks buatan Lensa (kutipan MAGMA dikecualikan) |

Aturan: status hilang (gagal-tertutup) bila data > 15 menit atau API tak terjangkau
(lihat `FREEZE_MAX_AGE_MIN`). Bila kredensial berakhir, masuk mode `beku` dengan banner.

## Rekomendasi sebagai data (informasi turunan)

| Endpoint | Keterangan |
|---|---|
| `GET /api/rekomendasi/{kode}` | Versi unik + diff + field (`jarak_km`, `sektor`, `sungai`, `sasaran`) |
| `GET /api/rekomendasi/{kode}/terkini.json` | Versi terkini (flat, siap dibaca sistem lain) |
| `GET /feed/perubahan-rekomendasi.atom` | Atom feed perubahan (catatan dokumen, bukan notifikasi HP) |
| `GET /api/lembar-perubahan/{kode}` | Data Lembar Perubahan (versi lama vs baru, cetak, QR) |

Query opsional: `start_date`, `end_date` (YYYY-MM-DD), `max_pages` (1–25).
`end_date` hari ini otomatis digeser ke kemarin (API menolak tanggal hari ini dengan 422).

## Zona resmi & cek titik (atribut apa adanya)

| Endpoint | Keterangan |
|---|---|
| `POST /api/cek-titik` | `{lat,lon}` → atribut `pmbgi:ga_rek` + `pmbgi:KRB_GA_2023_KSP` + gunung terdekat |
| `POST /api/zona-resmi` | `{lat,lon}` → atribut `pmbgi:zkgt_indonesia` + `pmbgi:prakiraan_{tahun}_{bulan}` |

Koordinat dikirim lewat body POST (bukan URL). Hasil GFI di-cache per titik
(dibulatkan 3 desimal, di-hash) tanpa menyimpan geometri.

## Kajian gerakan tanah

| Endpoint | Keterangan |
|---|---|
| `GET /api/kajian-sekitar?lat&lon&radius_km` | Kajian terdekat (haversine) + flag relokasi + ringkasan kategori |
| `GET /api/kasus-mirip/{id}` | 3 kasus mirip (kemiripan kata; label turunan) |
| `GET /api/kajian?limit=` | Daftar mentah kajian tersimpan |

## Desa, fasilitas, lembar

| Endpoint | Keterangan |
|---|---|
| `GET /api/desa?q=` | Pencarian gazetir desa (Kemendagri; perlu impor) |
| `GET /api/fasilitas?lat&lon&radius_km&jenis=` | Fasilitas OSM di sekitar titik + zona bila ada |
| `GET /api/fasilitas/daftar.csv?lat&lon&radius_km` | Unduhan CSV |
| `POST /api/lembar-desa/titik` | Data Lembar Desa untuk satu titik (koordinat tidak disimpan) |

## Peta (proxy WMS resmi)

| Endpoint | Keterangan |
|---|---|
| `GET /api/peta/wms?...` | Alias v3.5 dari `/api/geo/wms` (GetMap/GetFeatureInfo/GetLegendGraphic) |
| `GET /api/geo/wms?...` | Proxy lama (dipertahankan) |

Layer wajib ber-`workspace` `pmbgi:`. Cache 24 jam. GetMap saat ini ditolak WAF
upstream (HTTP 403); GetFeatureInfo & GetLegendGraphic berfungsi.

## Data pendukung (kompatibilitas lama)

`GET /api/volcanoes/*` (list/status/var), `/api/ground-movements/*`,
`/api/earthquakes/*`, `/api/areas/*`, `/api/dashboard/*`, `/api/cap/*`,
`/api/geo/my-location`, `/api/highlights`, `/api/press-releases`,
`GET /api/health`. Semua masih aktif.

## Skrip

- `scripts/pull_priority.py` — status, wilayah, VAR Semeru 90 hari, snapshot.
- `scripts/pull_history.py` — riwayat panjang Semeru + gunung lain.
- `scripts/sync_kajian.py` — tarik kajian gerakan tanah (opsional detail).
- `scripts/export_snapshot.py` — `snapshot.sqlite` tanpa kredensial (cron per jam).
- `scripts/fetch_osm_facilities.py` — tarik fasilitas OSM sekali (ODbL).
- `scripts/import_desa.py` — impor gazetir desa Kemendagri.
- `scripts/check_deploy.py` — uji koneksi vsi.esdm.go.id dari server deploy.
- `scripts/sample_wms_tiles.py` — probe GetMap terbatas (berhenti bila 403).

## Penjadwal server-side (opsional)

`SCHEDULER_ENABLED=1` mengaktifkan tugas latar di server:
- refresh status resmi tiap `SCHEDULER_STATUS_SEC` (default 300 dtk) — memakai
  gerbang API yang sama, sehingga tetap menaati login 1×/jam, throttle, dan kuota;
- uji kesesuaian tiap `SCHEDULER_KESESUAIAN_SEC` (default 900 dtk) dan simpan hasilnya.

Status penjadwal terlihat di `GET /api/health` (`scheduler.enabled/berjalan/runs`).
Default OFF agar dev/test tidak memanggil MAGMA; nyalakan di server/deploy.

---

# Endpoint API Lensa (modul data science, `lensa/`)

## ENDPOINTS (Backend Lensa)

Dokumen ringkas endpoint untuk tim. Detail skema: `/openapi.json` dan `/docs`.

### Publik (Lensa) - kontrak panduan
- `GET /api/status`
- `GET /api/status/{code}`
- `GET /api/rekomendasi/{code}`
- `GET /api/rekomendasi/{code}/terkini.json`
- `GET /api/kajian-sekitar?lat=&lon=&radius_km=`
- `POST /api/cek-titik` (JSON body: `lat`,`lon`)
- `POST /api/zona-resmi` (JSON body: `lat`,`lon`)
- `GET /api/desa?q=`
- `GET /api/kasus-mirip/{id_kajian}` (placeholder aman)
- `POST /api/lembar-desa/titik` (JSON body: `lat`,`lon`,`nama?`,`radius_km?`)
- `GET /feed/perubahan-rekomendasi.atom`
- `GET /api/peta/wms` (proxy WMS publik, whitelist request)

### API v1 (envelope Lensa)
- `GET /api/v1/health`
- `GET /api/v1/meta/sources`
- `GET /api/v1/meta/conformity`
- `GET /api/v1/volcanoes`
- `GET /api/v1/volcanoes/{code}/status`
- `GET /api/v1/volcanoes/{code}/reports?from=&to=&page=&limit=`
- `GET /api/v1/reports/{noticenumber}`
- `GET /api/v1/regions/provinces`
- `GET /api/v1/regions/cities?province_id=`
- `GET /api/v1/ground-movements?city_id=&from=&to=&page=&limit=`
- `GET /api/v1/ground-movements/{id}`
- `GET /api/v1/kabupaten/{city_id}/kajian`
- `GET /api/v1/recommendations?kategori=&code=&limit=`
- `GET /api/v1/reports/{noticenumber}/quakes`
- `GET /api/v1/reports/{noticenumber}/similar`

### Endpoint upstream MAGMA (hanya dipanggil backend)
- `POST /api/login/stakeholder`
- `GET /api/v2/volcano/list`
- `GET /api/v2/volcano/list/status`
- `GET /api/v2/volcano/var`
- `GET /api/v2/volcano/var/{code}?page=`
- `GET /api/v2/area/provinces`
- `GET /api/v2/area/cities?province_id=`
- `GET /api/v2/ground-movement*`
- `GET /api/public/geohazard/map-layer/wms` (publik, diproxy)

### Catatan
- Frontend tidak boleh memanggil MAGMA langsung.
- Status `unavailable` = fail-closed (jangan tampilkan level).
- Koordinat lembar-desa tidak disimpan.
