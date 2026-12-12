# Keamanan — Lensa MAGMA

## Kredensial
- `MAGMA_APP_ID` / `MAGMA_SECRET_KEY` / token **hanya** di server (`backend/.env`, root `.env`),
  keduanya gitignored. Tidak pernah dikirim ke frontend, log, atau `snapshot.sqlite`.
- `scripts/export_snapshot.py` menghapus tabel `token` dan meta login sebelum menulis snapshot.
- `.env.example` tanpa nilai asli. `.dockerignore` mengecualikan `.env`.

## Rahasia di git
- `.gitleaks.toml` + `.pre-commit-config.yaml` (hook gitleaks) + job CI `secrets`.
- Rahasia yang pernah ter-commit tetap terbaca di riwayat; karena itu pre-commit dipasang sejak commit pertama.

## Transport & header
- Produksi: HTTPS via Caddy (sertifikat otomatis).
- Middleware menambahkan `X-Content-Type-Options: nosniff`,
  `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`.
- CORS `*` hanya aman karena API read-only tanpa cookie/kredensial klien.

## Input & penyalahgunaan
- Validasi koordinat (`-90..90`, `-180..180`), `radius_km` (0–50), `max_pages` (1–25).
- Proxy WMS membatasi `request` ke GetMap/GetFeatureInfo/GetLegendGraphic, layer harus
  `pmbgi:`, ukuran piksel dibatasi, bbox divalidasi.
- Throttle internal 40/menit + kuota harian 5000 + `Retry-After`.

## Koordinat & privasi
- `POST /api/cek-titik`, `/api/zona-resmi`, `/api/lembar-desa/titik`: koordinat di body
  (bukan URL), tidak ditulis ke log/database. Cache GFI memakai titik dibulatkan 3 desimal
  yang di-hash, dan hanya menyimpan atribut (bukan geometri/koordinat mentah).
- "Lokasi saya sekarang" tidak menyimpan koordinat; QR tidak memuat koordinat.

## Informasi turunan
- Field/kategori/kasus mirip dihitung Lensa dan diberi label
  "Informasi turunan Lensa, bukan informasi resmi PVMBG".
- Teks MAGMA di-escape/ dijadikan teks sebelum dirender.

## Dependency
- `pip-audit` + SBOM (cyclonedx) di CI; `npm audit` untuk frontend.
