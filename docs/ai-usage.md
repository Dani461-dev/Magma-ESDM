# Penggunaan Asisten AI

- Alat: opencode (model taek/9router/taek)
- Tanggal: 11 Desember 2026
- Cakupan bantuan:
  - Merangkum referensi MAGMA Open API v2 dan memetakan endpoint.
  - Menyusun arsitektur gateway server-side, cache SQLite, dan penanganan batas pemakaian.
  - Menghasilkan kerangka kode backend FastAPI dan frontend Vite/React/Capacitor.
  - Menulis parser teks (gempa VAR, rekomendasi), parser CAP, dan komponen UI.
  - Menyusun dokumentasi dan checklist kepatuhan.

## Batasan yang dijaga

- AI **tidak** menghasilkan atau mengubah status, tingkat aktivitas, potensi, maupun
  rekomendasi kebencanaan. Semua teks tersebut diambil dari API MAGMA dan ditampilkan
  verbatim.
- Informasi turunan (ekstraksi gempa, versi, diff rekomendasi) diberi label
  "Informasi turunan Lensa, bukan informasi resmi PVMBG".
- Kredensial hanya berada di server (`.env`, gitignored) dan tidak pernah ditulis ke kode
  klien atau dokumen ini.
- Seluruh kode tetap ditinjau dan diuji oleh tim sebelum pengumpulan.
