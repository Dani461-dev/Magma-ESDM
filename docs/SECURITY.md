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
- CORS `*` aman karena API tidak memakai cookie. Admin BPBD memakai header `Authorization: Bearer`, jadi tidak rentan CSRF.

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

## Admin BPBD
- **Satu akun per pegawai, satu dashboard per instansi.** Admin mati sampai ada minimal satu akun aktif. Koordinator pertama dibuat pengelola server dengan `python scripts/buat_akun.py`; setelah itu koordinator menambah pegawai dari dashboard. Tidak ada pendaftaran mandiri, karena siapa pun bisa mengaku "BPBD Garut".
- Kata sandi disimpan sebagai hash scrypt (salt acak) di database; tidak pernah ada kata sandi asli di env, kode, atau log. Akun baru dan akun yang di-reset memakai kata sandi sementara acak (12 karakter, ditampilkan sekali) dan wajib menggantinya sebelum dashboard terbuka (minimal 10 karakter, bukan angka semua).
- Peran: **koordinator** (mengelola akun instansinya) dan **petugas** (meninjau, menyetujui, menolak). Setiap permintaan memeriksa ulang akun dan instansinya masih aktif, jadi akun yang dinonaktifkan langsung kehilangan akses, termasuk sesi yang sedang berjalan. Reset kata sandi dan ganti kata sandi mengeluarkan perangkat lain.
- **Batas wilayah.** Petugas hanya melihat draf yang wilayahnya terdampak, hanya bisa mengirim ke desa di kabupaten instansinya (dicek di server, bukan hanya di tampilan), dan hanya melihat log audit serta tinjauan instansinya sendiri. Nama instansi pada notifikasi diambil dari akun di server, bukan dari isian petugas, sehingga tidak bisa mengaku sebagai instansi lain. Data instansi lain dijawab "tidak ditemukan".
- Nama pengguna yang tidak dikenal dan kata sandi salah dijawab dengan pesan yang sama, dan hash tiruan tetap dihitung supaya lama respons tidak membocorkan nama pengguna yang terdaftar.
- Login mengembalikan token acak 256-bit. Database hanya menyimpan SHA-256 token. Sesi berakhir setelah `ADMIN_SESSION_HOURS` (default 8) dan dicabut saat keluar. Frontend menyimpan token di `sessionStorage`.
- 5 percobaan gagal per 15 menit per IP, lalu HTTP 429. Di belakang Caddy, IP dibaca dari entri paling kanan `X-Forwarded-For` (`TRUST_PROXY=1`).
- Log audit (`admin_audit`): masuk, gagal masuk, ditolak karena terkunci, keluar, setujui lembar (dengan hasil pengiriman push), tambah/nonaktifkan/reset akun, ganti kata sandi. Catatan masuk/keluar dan alamat IP tetap disimpan di server tetapi tidak ditampilkan di dashboard. Kata sandi tidak pernah dicatat. Tidak ada endpoint untuk mengubah atau menghapus log.
- Tidak ada siaran massal: satu persetujuan hanya memberi tahu perangkat yang mengikuti desa yang dipilih petugas (opt-in), satu notifikasi per perangkat.
- Draf otomatis tidak pernah terkirim sendiri. Draf yang belum disetujui atau ditolak tidak bisa dibaca publik (`/api/laporan-bpbd/{id}` → 404). Persetujuan bersifat sekali: draf yang sudah ditinjau ditolak dengan 409, termasuk saat dua petugas menekan bersamaan. Setujui, tolak, dan "periksa perubahan" tercatat di log audit.

## Ikuti tempat dan Web Push
- Server menyimpan endpoint push browser, kunci enkripsinya, dan kode desa yang diikuti (maks. 5). Tanpa nama, nomor HP, atau koordinat. Nama tempat buatan warga ada di `localStorage` perangkat.
- Endpoint langganan dibatasi ke layanan push yang dikenal (FCM, Mozilla, Apple, Windows) lewat HTTPS, supaya server tidak bisa dipakai memanggil alamat sembarang (SSRF).
- Langganan yang ditolak layanan push (HTTP 404/410) dihapus otomatis. Warga bisa berhenti kapan saja; daftar kosong menghapus langganan.
- Kunci VAPID dibuat dengan `python scripts/buat_vapid.py`; kunci privat hanya di `.env` server.

## Menu wilayah dan titik perkiraan

- Warga memilih provinsi, kabupaten/kota, kecamatan, desa dari menu (data gazetir Kemendagri lokal), tanpa mengetik koordinat.
- Hanya sebagian kecil desa punya titik acuan di data Lensa. Untuk desa lain, server mencari **titik perkiraan lewat OpenStreetMap Nominatim**. Yang dikirim ke layanan luar hanya nama wilayah yang dipilih (desa, kecamatan, kabupaten, provinsi), tidak ada lokasi atau identitas warga. Hasil harus memuat nama kabupaten atau provinsi yang dicari dan berada di Indonesia, lalu disimpan di tabel `wilayah_titik` supaya satu desa dicari sekali.
- Kepatuhan kebijakan Nominatim: maksimal 1 permintaan per detik (dikunci di server), `User-Agent` yang jelas tanpa data pribadi, dan batas 12 pencarian luar per IP per menit.
- Hasil perkiraan **selalu diberi label** ("titik perkiraan, bukan titik resmi") beserta tingkat ketelitiannya (desa, kecamatan, atau kabupaten). Titik resmi desa dari data Lensa tidak melewati layanan luar.

## Informasi turunan
- Field/kategori/kasus mirip dihitung Lensa dan diberi label
  "Informasi turunan Lensa, bukan informasi resmi PVMBG".
- Teks MAGMA di-escape/ dijadikan teks sebelum dirender.

## Dependency
- `pip-audit` + SBOM (cyclonedx) di CI; `npm audit` untuk frontend.

---

# Keamanan modul Lensa (data science, `lensa/`)

## SECURITY (Backend)

### Rahasia
- Simpan kredensial hanya di `.env` (di-ignore git). Jangan commit/log/cetak.
- Token MAGMA disimpan lokal di `.token.json` (di-ignore git).
- Jangan kirim kredensial di issue/chat publik.

### Guard & limit
- Login: maks 1 sukses/jam, 3 gagal/jam (lokal) + lock file anti login ganda.
- Throttle MAGMA: 40 req/menit; batas harian internal 4500 (dari 5000).
- Rate limit API Lensa: 429 + `Retry-After`.

### Data & privasi
- Lembar desa: koordinat dipakai untuk hitung respons, **tidak disimpan**.
- Teks PVMBG disimpan verbatim dengan atribusi sumber.
- `catatan_lensa` tidak boleh memuat kata prediksi/penilaian bahaya (cek `lensa/forbidden_words.py`).

### Hardening yang disarankan sebelum deploy publik
- Tambah header keamanan (CSP/HSTS/X-Content-Type-Options) via Caddy/reverse proxy.
- Jalankan gitleaks pre-commit.
- Jalankan `pip-audit` dan simpan SBOM.
- Batasi CORS ke domain frontend produksi.
