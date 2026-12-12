# Arsitektur Backend Lensa MAGMA

## Komponen

1. **MagmaClient (`lensa/magma_client.py`)**
   - Satu-satunya modul yang memanggil MAGMA.
   - Menangani login token, throttle, kuota harian, cache, retry 401.

2. **SQLite (`data/lensa.sqlite`)**
   - Tabel `cache` + `calls` untuk kontrol pemanggilan.
   - Tabel domain: `volcano`, `volcano_status_snapshot`, `var_report`, `ground_movement`, dll.
   - Tabel observability: `ingest_run`, `conformity_log`.

3. **Ingest worker (`lensa/app/ingest/jobs.py`)**
   - Proses terpisah dari API.
   - Menarik data dan upsert ke DB.
   - Menulis log run dan kursor backfill.

4. **FastAPI (`lensa/app/main.py`)**
   - Hanya membaca DB lokal.
   - Tidak memanggil MAGMA saat request user.

## Alur data

```text
MAGMA API -> MagmaClient -> SQLite -> FastAPI -> Frontend
```

## Fail-closed status

`get_official_status(code)`:
- ambil snapshot status terbaru.
- jika tidak ada snapshot => `unavailable`.
- jika umur snapshot > 15 menit => `unavailable`.
- jika conformity terakhir `mismatch` => `unavailable`.
- selain itu => kembalikan level/nama_level persis dari data MAGMA.

## Batasan MVP yang dibuat sekarang

- P0 endpoint aktif: health, volcano list, volcano status, report list/detail, meta sources/conformity.
- Ingest aktif: volcano list, volcano status, latest VAR.
- Backfill VAR: tersedia sebagai command terpisah.
- P1/P2 (ground movement endpoint penuh, kategori, similar, quake parser API) belum diaktifkan.
