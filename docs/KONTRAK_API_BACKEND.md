# Kontrak API Backend Lensa (untuk Frontend)

Dokumen ini adalah kontrak praktis untuk D1/D2. Sumber kebenaran tetap OpenAPI (`/openapi.json`).

## Base URL
- Lokal: `http://127.0.0.1:8000`
- Swagger: `/docs`

## Aturan wajib UI
- Jangan tampilkan level status jika status tidak tersedia (`status == "unavailable"` / `kedaluwarsa == true` pada status).
- Selalu tampilkan `sumber`, `diambil/diterbitkan` (waktu), dan disclaimer "bukan kanal peringatan resmi PVMBG".
- Teks PVMBG tampilkan apa adanya (verbatim), jangan diparafrase.
- Field turunan harus diberi label "Informasi turunan Lensa, bukan informasi resmi PVMBG".

## Endpoint kontrak (Panduan Tim v3.5)

### Status
- `GET /api/status`
- `GET /api/status/{code}`
Response fields: `code,status,level,nama_level,tanggal,waktu_berlaku,sumber,diterbitkan,diambil,kedaluwarsa,turunan,catatan`.

### Rekomendasi
- `GET /api/rekomendasi/{code}`
- `GET /api/rekomendasi/{code}/terkini.json`

### Cek titik (POST, body JSON, bukan query)
- `POST /api/cek-titik`
Body:
```json
{"lat": -8.15, "lon": 112.95}
```

### Zona resmi (POST)
- `POST /api/zona-resmi`
Body:
```json
{"lat": -7.40, "lon": 107.85}
```

### Kajian sekitar
- `GET /api/kajian-sekitar?lat=-7.4&lon=107.85&radius_km=10`

### Desa
- `GET /api/desa?q=garut`

### Kasus mirip
- `GET /api/kasus-mirip/{id_kajian}` (placeholder aman; bisa kosong sampai model dihitung)

### Lembar Desa (titik)
- `POST /api/lembar-desa/titik`
Body:
```json
{"lat": -7.4, "lon": 107.85, "nama": "Titik contoh", "radius_km": 10}
```
Catatan privasi: koordinat dipakai sekali untuk respons, tidak disimpan.

### Feed
- `GET /feed/perubahan-rekomendasi.atom`
- `GET /api/feed/perubahan-rekomendasi.atom` (alias)

## Endpoint P0 (format envelope lama / kompatibilitas)
- `GET /api/v1/health`
- `GET /api/v1/volcanoes`
- `GET /api/v1/volcanoes/{code}/status`
- `GET /api/v1/volcanoes/{code}/reports`
- `GET /api/v1/reports/{noticenumber}`
- `GET /api/v1/meta/sources`
- `GET /api/v1/meta/conformity`

## Endpoint P1 (tambahan)
- `GET /api/v1/regions/provinces`
- `GET /api/v1/regions/cities?province_id=...`
- `GET /api/v1/ground-movements`
- `GET /api/v1/ground-movements/{id}`
- `GET /api/v1/kabupaten/{city_id}/kajian`

## Contoh respons status unavailable (fail-closed)
```json
{
  "code": "SMR",
  "status": "unavailable",
  "level": null,
  "nama_level": null,
  "tanggal": "2026-12-12",
  "sumber": "https://vsi.esdm.go.id/data/api/v2/volcano/list/status",
  "diambil": "2026-12-12T04:40:00Z",
  "kedaluwarsa": true,
  "catatan": "Data status lebih lama dari batas aman tampil; status disembunyikan."
}
```
