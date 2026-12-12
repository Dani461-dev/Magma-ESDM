# ENDPOINTS (Backend Lensa)

Dokumen ringkas endpoint untuk tim. Detail skema: `/openapi.json` dan `/docs`.

## Publik (Lensa) - kontrak panduan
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

## API v1 (envelope Lensa)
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

## Endpoint upstream MAGMA (hanya dipanggil backend)
- `POST /api/login/stakeholder`
- `GET /api/v2/volcano/list`
- `GET /api/v2/volcano/list/status`
- `GET /api/v2/volcano/var`
- `GET /api/v2/volcano/var/{code}?page=`
- `GET /api/v2/area/provinces`
- `GET /api/v2/area/cities?province_id=`
- `GET /api/v2/ground-movement*`
- `GET /api/public/geohazard/map-layer/wms` (publik, diproxy)

## Catatan
- Frontend tidak boleh memanggil MAGMA langsung.
- Status `unavailable` = fail-closed (jangan tampilkan level).
- Koordinat lembar-desa tidak disimpan.
