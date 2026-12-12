# Pemetaan MAGMA Open API v2 (terverifikasi 11 Des 2026)

Base URL: `https://vsi.esdm.go.id/data`
Auth: `POST /api/login/stakeholder?app_id=&secret_key=` → `{ token, type, days_remaining, expired_at }`.
Semua `/api/v2/*` memakai header `Authorization: Bearer <token>`.
`/api/public/*` tanpa token.

Verifikasi langsung (bukan asumsi): login berhasil, `days_remaining: 2`,
`expired_at: 2026-12-13 00:00:00`.

## Bentuk respons terverifikasi

| Endpoint | Bentuk | Catatan |
|---|---|---|
| `/api/v2/volcano/list` | `Array` 69 item | `ga_code`, `ga_nama_gapi`, `ga_status` (angka), `ga_lat/lon_gapi`, `smithsonian_id`, `has_vona` |
| `/api/v2/volcano/list/status` | `{url, latest:[{level,status,jumlah,daftar_gunungapi}]}` | `daftar_gunungapi` = **array nama** |
| `/api/v2/volcano/list/status-date` | sama, `daftar_gunungapi` = `[{name,date}]` | Sumber teks status verbatim + tanggal berlaku |
| `/api/v2/volcano/var` | `Array` 69 item | per gunung: `gunung_api`, `laporan_terakhir` |
| `/api/v2/volcano/var/{code}` | `{data,links,meta}` | 15/halaman; `meta.last_page` |
| `/api/v2/volcano/var/{code}/{notice}` | `{gunung_api,laporan_terakhir,url,share}` | `gempa.deskripsi` = list kalimat |
| `/api/v2/volcano/var/filter` | `{data,links,meta}` | wajib `code`; `start_date`/`end_date`/`page` |
| `/api/v2/ground-movement` | `{data,links,meta}` | 15/halaman; total 214 saat dicek |
| `/api/v2/ground-movement/{id}` | `{success,data:{laporan,rekomendasi,share}}` | `deskripsi` panjang (~12k char) |
| `/api/v2/earthquake-tsunami` | `{data,links,meta}` | item punya `magnitude`, `latitude`, `longitude`, `deskripsi` (HTML) |
| `/api/v2/earthquake-tsunami/{id}` | `{success,data:{...}}` | `deskripsi`/`rekomendasi` HTML |
| `/api/v2/area/provinces` | `{success,data:[{id,name}]}` | 38 provinsi |
| `/api/v2/area/provinces/{id}/cities` | `{success,data:[...]}` | — |
| `/api/v2/geohazard-dashboard/statistics` | `{var,ven,vona}` | — |
| `/api/v2/geohazard-dashboard/rektek` | `{lapsus,gerakan-tanah,analisis-geologi}` | tiap item `{date,context,url}` |
| `/api/v2/home/esdm` | `{gunung_api,gerakan_tanah,gempa_bumi}` | `gunung_api` terbungkus, isi asli di `original` |
| `/api/v2/press-release` | `{data,links,meta}` | `route`, `detail_url` |
| `/api/public/cap/feed` | Atom XML | `entry.id` = `urn:magma:ven:<uuid>` / `urn:magma:vona:<notice>` |
| `/api/public/cap/ven/{uuid}` | CAP 1.2 XML | `<polygon>`/`<circle>` = `lat,lon` |
| `/api/public/geohazard/my-location?lat=&lng=` | `{success,data:{provinsi,kab_kota,ground_movement,earthquake,tsunami,volcano}}` | **wajib `lat` + `lng`** (bukan `lon`) |
| `/api/public/geohazard/map-layer/wms` | WMS | GetLegendGraphic & GetFeatureInfo OK; **GetMap 403 WAF** |

## Kuirk penting

1. `my-location` memakai `lng`, bukan `lon`. Tanpa `lng` → HTTP 400
   `"Required parameter 'lng' is missing"`.
2. `status` vs `status-date`: gunakan `status-date` untuk teks status per gunung.
3. GetFeatureInfo `info_format=application/json` mengembalikan **GeoJSON FeatureCollection**
   dengan geometri feature yang mengenai titik.
4. GetMap ditolak WAF F5 ("Request Rejected", support ID) walau memakai User-Agent browser,
   Referer, token, maupun `version=1.3.0`. Jangan menarik tile massal.
5. Banyak `deskripsi` kajian berupa HTML; harus dijadikan teks (anti-XSS).
6. Paginasi gaya Laravel: `data`, `links`, `meta` (`current_page`, `last_page`, `per_page`).
7. Respons login: `expired_at` dalam UTC (`2026-12-13 00:00:00`).

## Pemetaan ke backend Lensa

| Kebutuhan Lensa | Endpoint backend | Sumber MAGMA |
|---|---|---|
| Dasbor status | `/api/volcanoes/status` | `list` + `list/status-date` (digabung by nama) |
| Daftar & detail gunung | `/api/volcanoes`, `/api/volcanoes/{code}/var` | `list`, `var/{code}` |
| Pembaca VAR | `/api/volcanoes/{code}/var/{notice}` | `var/{code}/{notice}` + `parse_var` |
| Jejak Rekomendasi | `/api/volcanoes/{code}/jejak` | `var/filter` (multi-halaman) + diff |
| Gerakan tanah | `/api/ground-movements/*` | `ground-movement*` |
| Gempa & tsunami | `/api/earthquakes/*` | `earthquake-tsunami*` |
| Wilayah | `/api/areas/*` | `area/*` |
| Dasbor | `/api/dashboard/*`, `/api/highlights` | `geohazard-dashboard/*`, `home/esdm` |
| CAP | `/api/cap/*` | `public/cap/*` |
| Peta/cek lokasi | `/api/geo/my-location`, `/api/geo/wms` | `public/geohazard/*` |
