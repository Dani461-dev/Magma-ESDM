# Skrip Demo (≈2 menit)

1. **Dasbor** (`/`) — tunjukkan ringkasan tingkat aktivitas (teks `status` verbatim),
   sumber "MAGMA Indonesia, PVMBG", waktu ambil, dan disclaimer "bukan kanal resmi".
2. **Gunung Api** (`/gunung`) — cari "Semeru"/"Ibu", buka detail. Tunjukkan status
   verbatim, tanggal berlaku, dan rekomendasi terbaru.
3. **Laporan** (`/laporan`) — buka satu VAR. Sorot rekomendasi verbatim, lalu panel
   "Ekstraksi gempa" dengan label "Informasi turunan Lensa".
4. **Jejak Rekomendasi** (`/jejak?code=LEW`) — tunjukkan versi, persentase kemiripan,
   dan diff tambah/hapus. Tegaskan ini turunan Lensa, bukan info resmi PVMBG.
5. **Peta Risiko** (`/peta`) — klik area Garut. Tunjukkan hasil cek lokasi (gerakan
   tanah/gempa), legenda WMS. Sebutkan raster GetMap sedang ditolak WAF upstream dan
   Lensa tidak menarik tile massal.
6. **CAP** (`/cap`) — buka satu VEN. Tunjukkan instruksi dan area; tegaskan Lensa hanya
   membaca, tidak menerbitkan ulang.
7. **Sumber** (`/sumber`) — tunjukkan ringkasan kepatuhan dan endpoint yang dipakai.
8. **Mobile** — buka aplikasi hasil Capacitor (Android/iOS) atau tampilan responsif web.
   Tunjukkan alur yang sama berjalan di layar kecil.

Pesan kunci: status/rekomendasi selalu verbatim; Lensa menambah pembacaan yang jelas
(ekstraksi, versi, diff, cek lokasi) dan selalu memberi label turunan serta disclaimer.
