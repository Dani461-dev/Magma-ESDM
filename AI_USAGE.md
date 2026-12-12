# AI Usage — Lensa MAGMA

Setiap anggota mencatat penggunaan asisten AI dan harus bisa menjelaskan kodenya.
Asisten AI tidak pernah menghasilkan atau mengubah status/rekomendasi kebencanaan;
semua teks dari MAGMA ditampilkan verbatim.

## Peran A — Backend & Infrastruktur
- Alat: opencode (model taek/9router/taek).
- Bantuan: menyusun struktur gateway (token tunggal, throttle, kuota), skema SQLite,
  tabel domain (rekomendasi_versi, kajian, desa, fasilitas, area_cache, kesesuaian),
  endpoint API Lensa, proxy WMS, mode beku, skrip data (pull/snapshot/OSM/check-deploy),
  konfigurasi Docker/Caddy/CI/gitleaks, dan tes.
- Ditinjau & diuji: `pytest` (23 tes), uvicorn, endpoint diuji terhadap data MAGMA asli.
- Tidak ada rahasia yang ditulis ke kode; kredensial hanya di `.env` (gitignored).

## Peran B — Data Science
- (diisi B) Alat dan bantuan: ekstraksi field, haversine, kasus mirip, kategori, evaluasi.

## Peran D1 — Frontend Engineer
- (diisi D1)

## Peran D2 — UI/UX Designer & Riset
- (diisi D2)
