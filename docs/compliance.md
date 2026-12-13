# Checklist Kepatuhan Lensa MAGMA

Diperiksa terhadap aturan MAGMA API Hackathon 2026.

## Kredensial & akses
- [x] Semua panggilan MAGMA dilakukan dari backend. Frontend tidak memegang `app_id`,
      `secret_key`, atau token.
- [x] Kredensial dibaca dari environment (`backend/.env`), `.env` masuk `.gitignore`;
      `.env.example` tanpa nilai asli.
- [x] Login sekali lalu token dipakai ulang (disimpan di SQLite, bukan login tiap request).
- [x] Batas login: 1 sukses/jam, maks 10 gagal/jam; 429 dihormati.
- [x] Throttle internal 40/menit + kuota harian 5000 + `Retry-After`.
- [x] Hanya endpoint yang tercantum di dokumentasi; allowlist path di gateway.
- [x] Tidak ada scanning/fuzzing/brute force.

## Penyajian data
- [x] Status/tingkat aktivitas ditampilkan persis dari field `status` (verbatim).
- [x] Tidak mengubah/menafsirkan/memprediksi status.
- [x] Data potensi/kerentanan (KRB, ZKGT, prakiraan) ditampilkan apa adanya lewat API/WMS,
      tidak dimodelkan ulang.
- [x] Setiap tampilan bencana memuat **"Sumber: MAGMA Indonesia, PVMBG"**, waktu
      terbit/pembaruan, dan **"Aplikasi ini bukan kanal peringatan resmi PVMBG"**.
- [x] Data cache/kedaluwarsa ditandai (`isStale`/banner), tidak tampil sebagai kondisi terkini.
- [x] Informasi turunan (ekstraksi gempa, versi/diff rekomendasi) diberi label
      **"Informasi turunan Lensa, bukan informasi resmi PVMBG"**.
- [x] Teks API di-escape/ dijadikan teks sebelum render (anti-XSS).

## Geospasial & CAP
- [x] WMS memakai nama layer ber-`workspace` `pmbgi:`; request hanya
      GetMap/GetFeatureInfo/GetLegendGraphic.
- [x] Cache WMS 24 jam; tidak menarik tile massal; halaman peta memakai legenda + cek titik.
- [x] Tile/hasil WMS menyertakan sumber & waktu pembaruan (header + UI).
- [x] CAP dibaca saja; Lensa tidak menerbitkan ulang. Koordinat polygon/circle diubah dari
      `lat,lon` ke `[lon,lat]` untuk pemetaan.

## Mode snapshot
- [x] Bila kredensial/token tidak tersedia, backend menyajikan cache terakhir dengan penanda
      `isStale`/snapshot dan label "bukan kondisi terkini".

## Repositori
- [x] Git digunakan; commit sah mulai 6 Desember.
- [x] `npm audit` / `pip-audit` final dijalankan 13 Des 2026: hasil di `docs/AUDIT_DEPENDENSI.md`.
- [ ] Pastikan tidak ada secret di riwayat commit (`gitleaks` / cek manual).
- [ ] Sertakan video demonstrasi singkat.
