# Lensa MAGMA — Panduan Proyek dan Peran Tim

**Versi 2 · 11 Desember 2026 · MAGMA API Hackathon 2026 (PVMBG – Badan Geologi)**

Dokumen ini berisi dua bagian:
- **Bagian I — Penjelasan proyek:** apa yang kita bangun dan kenapa.
- **Bagian II — Peran tim:** apa yang dikerjakan setiap orang, kapan, dan kapan dianggap selesai.

> **Pitch 30 detik:** "Saat longsor terjadi, pemda menunggu kajian PVMBG. Tetapi kajian lama tersimpan sebagai laporan panjang yang terpisah-pisah, dan rekomendasinya mudah terlupa. Lensa MAGMA mengubah laporan resmi MAGMA menjadi ingatan per kabupaten. Staf BPBD Garut bisa melihat semua rekomendasi PVMBG di wilayahnya dalam satu halaman, tindakan apa yang paling sering diminta, dan apa yang direkomendasikan PVMBG untuk kasus serupa di tempat lain. Semuanya dikutip apa adanya, dengan sumber dan waktu terbit. Status gunung api diuji otomatis agar selalu sama persis dengan MAGMA. Lensa bukan kanal peringatan. Lensa membantu rekomendasi resmi dibaca dan dipakai."

---

# BAGIAN I — PENJELASAN PROYEK

## 1. Lensa MAGMA itu apa?

Lensa MAGMA adalah aplikasi web yang **mengumpulkan, merapikan, dan mengutip apa adanya** semua kajian dan rekomendasi resmi PVMBG untuk satu kabupaten, dengan data dari MAGMA API.

- **Pengguna utama:** staf BPBD kabupaten, misalnya yang harus menyiapkan rapat koordinasi atau menjawab pertanyaan relokasi.
- **Pengguna kedua:** perangkat desa dan relawan, lewat lembar ringkas yang bisa dicetak.
- **Cerita utama:** Kabupaten **Garut** (gerakan tanah; berstatus siaga darurat sampai 30 April 2027).
- **Sorotan gunung api:** **Semeru** di Kabupaten Lumajang.

Lensa **tidak** memprediksi bencana, **tidak** membuat status sendiri, dan **bukan** kanal peringatan resmi.

## 2. Masalahnya apa?

MAGMA sudah bagus. Versi terbarunya (Oktober 2026) punya peta, cek lokasi rawan bencana, seismograf, grafik 90 hari, dan API agar BPBD bisa memakai datanya. Pengiriman informasi juga sudah berjalan: PVMBG mengirim status dan rekomendasi ke BPBD lewat surat, telepon, SMS, dan grup WhatsApp.

**Masalah sebenarnya muncul setelah informasi sampai:**

- **Pemda menunggu kajian PVMBG** sebelum memutuskan relokasi: Garut (2020), Cianjur (2025), Bandung Barat (2026).
- **Rekomendasi dipakai berbeda:** di Raung 2015, rekomendasi PVMBG 3 km, tetapi rencana daerah memakai 20 km.
- **Rekomendasi tidak masuk aturan pengelola:** di Marapi 2023, SOP pendakian tidak memuat larangan 3 km dari PVMBG. 23 pendaki meninggal.
- **Rekomendasi lama hilang dari ingatan:** kajian tersimpan sebagai PDF atau laporan panjang yang terpisah-pisah, dan pesan WhatsApp cepat tenggelam.

Selain itu, laporan MAGMA ditulis dalam **bahasa teknis**. Satu kajian gerakan tanah bisa belasan ribu karakter, dan angka gempa ditulis sebagai kalimat panjang.

**Intinya:** rekomendasinya ada, tetapi sulit **ditemukan kembali**, **dibandingkan**, dan **dipakai** saat keputusan harus diambil.

## 3. Apa yang dilakukan Lensa?

| Lensa melakukan | Lensa tidak melakukan |
|---|---|
| Mengumpulkan semua kajian PVMBG per kabupaten dalam satu halaman | Memprediksi erupsi atau longsor |
| Mengutip rekomendasi **persis** seperti aslinya, dengan tautan ke MAGMA | Menulis ulang atau meringkas rekomendasi dengan AI |
| Mengelompokkan rekomendasi berdasarkan jenis tindakan | Membuat skor risiko atau menyebut desa "aman" / "rawan" |
| Menampilkan status gunung api persis seperti MAGMA | Menghitung status sendiri |
| Menjelaskan istilah dan memberi konteks angka (median, tertinggi) | Menilai aktivitas "tinggi", "meningkat", atau "tidak biasa" |
| Mencari kasus mirip di kabupaten lain | Menyarankan tindakan sendiri |

## 4. Seperti apa tampilannya?

### Halaman "Rapor Garut"
1. **Buku besar kajian.** Peta dan tabel semua kajian gerakan tanah PVMBG di Garut. Bisa difilter per kecamatan, tahun, dan jenis tindakan. Setiap kajian menampilkan rekomendasi asli dan tautan ke MAGMA.
2. **Jenis rekomendasi terbanyak.** Contoh: "drainase: 14 dari 23 kajian". Selalu ditulis sebagai hitungan, bukan persen. Bisa dibandingkan dengan Jawa Barat dan nasional.
3. **Kasus mirip.** Tiga kajian paling mirip dari kabupaten lain, beserta rekomendasi PVMBG di sana.
4. **Kartu gunung api** (Guntur dan Papandayan): status resmi, "Yang diminta PVMBG", dan angka gempa beserta penjelasannya.

### Contoh kartu gunung api (sorotan Semeru)

> **Gunung Semeru — Status resmi: Level III (Siaga)**, berlaku sejak 29 Nov 2025
> *Sumber: MAGMA Indonesia, PVMBG · Diterbitkan [tanggal, jam] WIB*
>
> **Yang diminta PVMBG** (kutipan asli):
> "Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km dari puncak …"
>
> **Riwayat perubahan rekomendasi:** versi lama dan baru ditampilkan berdampingan; angka km, sektor, dan nama sungai yang berubah disorot.
>
> **Gempa letusan: 25 kali** (periode 00:00–06:00)
> Artinya: getaran yang tercatat saat gunung melontarkan material.
> Sejak status saat ini berlaku: median X kali, tertinggi Y kali.
>
> *Aplikasi ini bukan kanal peringatan resmi PVMBG.*

### Fitur pendukung
- **Cari Rekomendasi.** Kotak pencarian berbahasa sehari-hari, misalnya "rekomendasi longsor di Pakenjeng". Hasilnya **hanya kutipan asli** dan tautannya; tidak ada AI yang mengarang jawaban. Pertanyaan status diarahkan ke kartu status resmi, dan pertanyaan prediksi ("kapan meletus?") ditolak dengan sopan.
- **Lembar ringkas cetak.** Satu halaman A4 per kabupaten untuk dibawa ke rapat atau ditempel di balai desa.
- **Notifikasi kecil.** Satu topik ntfy per kabupaten saat ada laporan letusan atau kajian gerakan tanah baru. Server ntfy di-host sendiri dan hanya Lensa yang boleh mengirim, supaya tidak ada peringatan palsu.
- **Halaman "Kesesuaian status".** Hasil uji otomatis, misalnya "12/12 cocok · diperiksa 13 Des 2026, 10.30 WIB".
- **Halaman "Metode & Evaluasi".** Cara kerja dan akurasi analisis data.

## 5. Peran data science

Setiap analisis menjawab **satu pertanyaan nyata dari BPBD**:

| # | Pertanyaan BPBD | Jawaban Lensa | Metode | Pemegang |
|---|---|---|---|---|
| Q1 | "Di mana saja PVMBG pernah mengkaji, dan apa rekomendasinya?" | Buku besar kajian per kabupaten | Penarikan data API, normalisasi nama wilayah | C |
| Q2 | "Tindakan apa yang paling sering diminta PVMBG di sini?" | Hitungan "x dari N kajian" per jenis tindakan | Memecah rekomendasi per butir, kategori berbasis aturan (multi-label) | C |
| Q3 | "Untuk kasus seperti ini, apa rekomendasi PVMBG di tempat lain?" | Tiga kasus paling mirip | Embedding (multilingual-e5-small) vs pencarian kata (BM25) | C |
| Q4 | "Apa yang berubah dari rekomendasi Semeru, dan kapan?" | Riwayat perubahan rekomendasi | Perbandingan versi teks (difflib) + ekstraksi angka dan satuan | B |
| Q5 | "Apa arti angka gempa di laporan ini?" | Penjelasan istilah + median dan nilai tertinggi | Parser kalimat gempa + statistik deskriptif | B |

**Mengubah teks menjadi data.** Angka gempa di MAGMA berbentuk kalimat seperti:

```
"4 kali gempa Hembusan dengan amplitudo 7.0-19.0 mm dan lama gempa 25.0-47.0 detik."
```

Parser mengubahnya menjadi tabel (jenis, jumlah, amplitudo, durasi). Kalau parser tidak yakin, kalimat aslinya yang ditampilkan, bukan angka tebakan.

**Validasi:**

| Yang diuji | Label manual | Yang dilaporkan |
|---|---|---|
| Kalimat gempa 2015–2026, dari 6 gunung | 150 (50 pengembangan, 100 uji akhir dibekukan) | Presisi & recall per kolom, selang kepercayaan 95%, jumlah salah baca diam-diam |
| Butir rekomendasi gerakan tanah | 200 (40 dilabel dua orang) | Presisi & recall per kategori, kappa Cohen |
| Kasus mirip | 15 kueri × 3 hasil | Presisi@3, embedding vs BM25 |
| Cari Rekomendasi | 50 kueri, termasuk 10+ jebakan prediksi | Penolakan prediksi 100%, setiap jawaban punya kutipan + tautan |

**Sengaja tidak dilakukan:** klasterisasi pola gempa, deteksi anomali, skor risiko, chatbot berbasis LLM. Semua itu bisa terbaca sebagai penilaian atau prediksi.

## 6. Menjaga akurasi dan mematuhi aturan

1. **Satu sumber kebenaran status.** Semua tampilan mengambil status dari satu fungsi yang membaca MAGMA API.
2. **Gagal-tertutup.** Kalau data status lebih tua dari 15 menit atau API tidak bisa dihubungi, status disembunyikan dan diganti "Status terkini tidak dapat diverifikasi — lihat MAGMA". Jangan pernah menulis "tidak ada laporan baru" kalau sebenarnya belum memeriksa.
3. **Uji kesesuaian otomatis** setiap ada perubahan kode dan setiap 30 menit. Hasilnya tampil di halaman "N/N cocok" dan di video.
4. **Pemeriksa kata terlarang** untuk teks buatan Lensa: "prediksi", "aman", "berbahaya", "meningkat", atau nama level resmi di luar kolom status. Kutipan asli PVMBG dikecualikan.
5. **Atribusi di setiap tampilan:** "Sumber: MAGMA Indonesia, PVMBG", waktu terbit, dan "Aplikasi ini bukan kanal peringatan resmi PVMBG".
6. **Label kosong yang jujur:** "Belum ada kajian PVMBG di arsip MAGMA untuk wilayah ini. Ketiadaan kajian tidak berarti tidak ada bahaya."
7. **Keamanan:** secret key hanya di server (`.env`), teks MAGMA selalu di-escape, validasi input, HTTPS, `pip-audit`, daftar komponen dari SBOM, tanpa logo PVMBG/Badan Geologi/ESDM.

## 7. Data dan API

**MAGMA tetap sumber utama.** Panitia mengizinkan API lain asalkan MAGMA tetap komponen utama.

| Sumber | Keputusan | Untuk apa |
|---|---|---|
| **MAGMA API** (status, laporan aktivitas, gerakan tanah, wilayah) | **Pakai, utama** | Semua fitur |
| **MAGMA publik** (CAP, cek lokasi, layer peta) | **Pakai** | Poligon zona resmi, pemicu notifikasi |
| OpenStreetMap | Pakai, terbatas | Batas desa cadangan, sungai, peta dasar (wajib atribusi) |
| WorldPop 2020 | Pakai (kalau sempat) | Perkiraan penduduk di zona resmi, dibulatkan |
| InaRISK, BMKG | Tautan keluar saja | BMKG mewajibkan izin tertulis untuk integrasi |
| API curah hujan, GADM | **Hindari** | Hujan + zona bisa terbaca sebagai peringatan dini tidak resmi; lisensi GADM non-komersial |

**Batas API:** 60 permintaan per menit, 5.000 per hari (reset pukul 07.00 WIB), login maksimal sekali per jam. Semuanya dihitung **per App ID**, jadi **hanya A yang memanggil API**.

## 8. Cara kerja sistem

```
MAGMA API  ──►  Server Lensa (satu pintu, cache, batas kuota)   ← dipegang A
                    │
                    ▼
             Database SQLite (data mentah + waktu ambil + sumber)
                    │
                    ▼
     Pengolahan: parser gempa · versi rekomendasi        ← B
                 kategori · kasus mirip · pencarian       ← C
                    │
                    ▼
     Web (FastAPI): Rapor Garut · Rapor Lumajang · Cari ·   ← D
                    Metode & Evaluasi · Kesesuaian Status · Cetak
                    │
          ┌─────────┴──────────┐
          ▼                    ▼
   Notifikasi ntfy      Uji otomatis (GitHub Actions)     ← A
   (self-host)          kesesuaian status · parser · kata terlarang
```

**Stack:** Python, FastAPI, Jinja2, SQLite, pandas, scikit-learn, sentence-transformers (multilingual-e5-small), rank_bm25, MapLibre + OpenFreeMap, ntfy, pytest, Playwright, pip-audit, Docker. **Semua lisensi diverifikasi ulang sebelum submit.**

## 9. Fitur bertingkat

**Aturan main:** fitur Pembeda baru dikerjakan setelah semua Wajib berjalan. Pada **Sabtu 17.00 (Checkpoint 2)**, semua "Kalau sempat" dicoret kalau Wajib belum selesai.

| Tingkat | Fitur | Pemegang |
|---|---|---|
| **Wajib** | W1 Satu pintu API + cache | A |
| | W2 Status resmi + gagal-tertutup + uji kesesuaian + halaman "N/N cocok" | A |
| | W3 Buku besar kajian Garut (peta + tabel + filter) | C (data) + D (tampilan) |
| | W4 Jenis rekomendasi terbanyak + kategori tervalidasi | C |
| | W5 Parser gempa + evaluasi | B |
| | W6 Kartu gunung Garut (Guntur, Papandayan) | B (data) + D (tampilan) |
| | W7 Atribusi, kata terlarang, `.env`, pip-audit, SBOM, `AI_USAGE.md` | A |
| | W8 Minimal satu suara pengguna + uji pemahaman kecil | D |
| | W9 Video 3 menit + `docker compose up` + RUNBOOK | D + A |
| **Pembeda** | P1 Kasus mirip | C |
| | P2 Cari Rekomendasi tanpa LLM | C |
| | P3 Sorotan Semeru + riwayat perubahan rekomendasi | B + D |
| | P4 Lembar ringkas cetak | D |
| | P5 Notifikasi ntfy (self-host, kirim terkunci) | A |
| | P6 Tampilan Ringkas/Lengkap | D |
| | P7 `SCHEMA_PROPOSAL.md` + `EVALUATION.md` | B |
| **Kalau sempat** | Desa + perkiraan penduduk di zona resmi · panduan membaca seismograf · paket data terbuka · cek aksesibilitas | — |
| **Dicoret** | Chatbot LLM, Web Push, Telegram, klasterisasi gempa, deteksi anomali, skor risiko, data hujan | — |

## 10. Bukti dampak

1. **Suara pengguna asli:** 1–3 orang dari BPBD Garut/Lumajang, perangkat Desa Tangguh Bencana, atau relawan, dengan izin mengutip.
2. **Tugas terukur:** "Temukan rekomendasi PVMBG untuk Kecamatan Y": berapa detik di MAGMA vs di Lensa.
3. **Uji pemahaman kecil:** 5–8 orang, dilaporkan sebagai hitungan ("4 dari 5 benar"), **bukan persen**.
4. **Replay historis:** satu kajian Garut lama dicari di MAGMA dan di Lensa, direkam dengan stopwatch.
5. **Jalur adopsi:** rencana 30/60/90 hari dan usulan field terstruktur untuk API PVMBG.

## 11. Penilaian jujur

| Kriteria | Bobot | v1 | v2 dieksekusi baik | v2 realistis |
|---|---|---|---|---|
| Relevansi & dampak | 25 | 15 | 20 | 17 |
| Inovasi | 20 | 11 | 16 | 14 |
| Integrasi API MAGMA | 20 | 15 | 18 | 16 |
| Fungsionalitas & teknis | 20 | 10 | 17 | 15 |
| Keberlanjutan | 15 | 8 | 12 | 10 |
| **Total** | 100 | **59** | **83** | **72** |

Untuk mendekati 90 dibutuhkan pengguna BPBD yang benar-benar mencoba Lensa, pesan tertulis "bersedia mencoba", momen "aha" yang jelas di demo, dan demo tanpa cela. Plafon realistisnya **85–88**.

**Risiko terbesar:** satu status yang berbeda dari MAGMA = **gugur**.

---

# BAGIAN II — PERAN TIM

## 12. Ringkasan peran

| Peran | Fokus | Memegang fitur |
|---|---|---|
| **A — API & Infrastruktur** | Data masuk dengan benar, aman, dan selalu sesuai MAGMA | W1, W2, W7, W9 (teknis), P5 |
| **B — Data Science Gunung Api** | Laporan gunung api menjadi data yang benar dan bisa dijelaskan | W5, W6 (data), P3, P7 |
| **C — Data Science Gerakan Tanah** | Kajian gerakan tanah menjadi buku besar, kategori, dan pencarian | W3 (data), W4, P1, P2 |
| **D — Produk (Frontend + UI/UX)** | Pengguna paham dalam hitungan detik; bukti pengguna dan video | W3, W6 (tampilan), W8, W9 (video), P4, P6 |

**Aturan bersama:**
- Hanya **A** yang memegang App ID dan Secret Key. Yang lain bekerja dari `snapshot.sqlite`.
- Setiap orang harus bisa **menjelaskan kodenya sendiri** saat presentasi final, termasuk bagian yang dibuat dengan bantuan AI.
- Setiap orang mencatat asisten AI yang dipakai dan kegunaannya di `AI_USAGE.md`.
- Satu repo, satu branch per peran, merge ke `main` lewat pull request kecil.
- Laporan kemajuan singkat di grup tim setiap checkpoint.

---

## 13. A — API & Infrastruktur

**Tujuan:** semua data dari MAGMA masuk dengan benar, tidak melanggar batas kuota, aman, dan status yang tampil **selalu sama** dengan MAGMA.

### Tanggung jawab
1. **Satu pintu API**
   - Login maksimal sekali per jam (pakai kunci agar tidak ada login ganda), token disimpan di server.
   - Pembatas 40 permintaan per menit, penghitung kuota harian, tangani error 429 dengan menunggu sesuai `Retry-After`.
   - Daftar endpoint yang boleh dipanggil (hanya yang ada di dokumentasi resmi).
   - Cache SQLite: simpan `raw_json`, `source_endpoint`, `published_at`, `fetched_at`.
2. **Penarikan data**
   - Status gunung api, wilayah (provinsi/kabupaten/kecamatan), semua kajian gerakan tanah (daftar + detail).
   - Sampel laporan aktivitas untuk label B (1 halaman per gunung × tahun, sekitar 72 panggilan).
   - Arsip Semeru sejak Juli 2024 (Sabtu pagi, setelah kuota reset).
   - Bagikan `snapshot.sqlite` setiap jam.
3. **Status resmi dan uji kesesuaian**
   - Fungsi `status_resmi(kode)` yang dipakai semua tampilan.
   - Gagal-tertutup: data lebih tua dari 15 menit → status disembunyikan.
   - Uji kesesuaian otomatis (pytest + Playwright) di setiap push dan setiap 30 menit lewat GitHub Actions.
   - Halaman "Kesesuaian status" (N/N cocok).
   - Uji kekacauan: matikan akses API, pastikan banner "belum dapat memeriksa" muncul.
4. **Keamanan dan kepatuhan**
   - `.env.example`, gitleaks (tidak ada rahasia di riwayat git), header keamanan, validasi input, pembatas untuk endpoint Lensa sendiri.
   - `pip-audit` dan SBOM (cyclonedx-py) di CI; daftar komponen dibuat dari SBOM.
   - Pemeriksa kata terlarang di CI.
5. **Deploy dan notifikasi**
   - HTTPS (Caddy), Docker Compose, `docker compose up` jalan dari mesin bersih.
   - ntfy self-host: publik hanya bisa membaca, hanya Lensa yang bisa mengirim; hanya meneruskan CAP berstatus *Actual*.

### Hasil yang diserahkan
`snapshot.sqlite`, fungsi/endpoint status, CI hijau, aplikasi live dengan HTTPS, `ENDPOINTS.md`, `RUNBOOK.md`, `SECURITY.md`, daftar komponen + lisensi.

### Selesai bila
- Log menunjukkan login ≤1×/jam dan tidak ada panggilan di luar daftar endpoint.
- Uji kesesuaian dan uji kekacauan lulus.
- Aplikasi jalan dari mesin bersih dengan satu perintah.

### Bergantung pada / diandalkan oleh
- Diandalkan **semua orang** (data). Snapshot pertama paling lambat **Jumat 23.00**.

---

## 14. B — Data Science Gunung Api

**Tujuan:** laporan aktivitas gunung api berubah menjadi data yang **benar**, terukur akurasinya, dan bisa dijelaskan ke orang awam tanpa menafsirkan status.

### Tanggung jawab
1. **Parser laporan aktivitas**
   - Kembangkan `parse_var.py` (sudah ditambal, 14 uji golden lulus).
   - Lengkapi kamus jenis gempa dari jenis yang benar-benar muncul di arsip; jenis baru ditandai "perlu tinjauan".
   - Cek kewajaran: amplitudo minimum ≤ maksimum, jumlah ≥ 0.
2. **Validasi**
   - Ambil 150 kalimat acak dari 2015–2026 dan minimal 6 gunung (Semeru, Merapi, Guntur, Papandayan + 2 lain).
   - Bagi menjadi 50 pengembangan + **100 uji akhir yang dibekukan** (jangan dipakai memperbaiki parser).
   - Hitung presisi & recall per kolom, selang kepercayaan 95%, dan jumlah salah baca diam-diam.
   - Semua kalimat berlabel masuk ke uji golden.
3. **Kartu gunung**
   - Angka gempa terbaru + penjelasan istilah (kutip dari Glosarium MAGMA dengan tautan).
   - Statistik deskriptif: "sejak status saat ini berlaku: median X, tertinggi Y". **Tanpa** kata "tinggi", "meningkat", "normal".
   - Kotak "Yang diminta PVMBG" (rekomendasi verbatim).
4. **Riwayat perubahan rekomendasi (Semeru)**
   - Cek dulu apakah MAGMA sudah menampilkan riwayat rekomendasi. Kalau sudah, turunkan ke "Kalau sempat".
   - Normalisasi teks, simpan tiap versi unik, bandingkan dengan `difflib`, sorot angka km/sektor/nama sungai.
5. **Dokumen**
   - `EVALUATION.md` (bagian parser), `SCHEMA_PROPOSAL.md` (field terstruktur yang bisa ditambahkan PVMBG ke API).

### Hasil yang diserahkan
Tabel `gunung_kartu` dan `rekomendasi_versi`, `evaluation.json` (bagian gunung api), uji golden, dua dokumen di atas.

### Selesai bila
- 100 kalimat uji dilaporkan dengan angka dan selang kepercayaan, termasuk kesalahannya.
- Setiap angka di kartu punya kalimat sumber dan waktu terbit.

### Bergantung pada / diandalkan oleh
- Butuh sampel laporan dari **A** (Jumat malam) dan arsip Semeru (Sabtu pagi).
- **D** butuh tabel kartu paling lambat Sabtu 12.00.

---

## 15. C — Data Science Gerakan Tanah

**Tujuan:** kajian gerakan tanah PVMBG menjadi buku besar per kabupaten, kategori tindakan yang tervalidasi, kasus mirip, dan pencarian yang hanya mengutip.

### Tanggung jawab
1. **Buku besar kajian (Q1)**
   - Normalisasi nama wilayah, tandai "kajian lahan relokasi" dari judul.
   - Cocokkan jumlah kajian Garut dengan daftar di situs MAGMA (harus sama).
   - Hitung 10 besar kabupaten dengan kajian terbanyak, berlabel "konsentrasi kajian, bukan semua kejadian".
2. **Kategori rekomendasi (Q2)**
   - Pecah rekomendasi per butir.
   - Baca 30 butir pertama, lalu finalkan kategori. Draf awal: relokasi; larangan/pembatasan membangun; drainase dan air; penataan/perkuatan lereng; vegetasi; pemantauan saat hujan; sosialisasi dan rambu; kajian lanjutan; penanganan darurat/infrastruktur; kelayakan lahan relokasi.
   - K-Means pada embedding boleh dipakai di balik layar untuk *mengusulkan* kategori, bukan sebagai fitur.
   - Label 200 butir (80 pengembangan + 120 uji), 40 dilabel ganda bersama D; hitung presisi, recall, dan kappa.
   - Hitungan "x dari N kajian" untuk Garut, Jawa Barat, nasional. Setiap kategori diberi label "kategori bantu Lensa, bukan klasifikasi resmi PVMBG".
3. **Kasus mirip (Q3)**
   - Embedding multilingual-e5-small (ingat awalan `query:` / `passage:`) dan BM25, bandingkan dengan presisi@3 pada 15 kueri.
4. **Cari Rekomendasi**
   - Router kata kunci: pertanyaan status → kartu status resmi; pertanyaan prediksi → tolak dengan sopan.
   - Pencarian hibrida BM25 + embedding, tampilkan 3 kutipan asli teratas + judul, lokasi, tanggal, tautan.
   - Di bawah ambang skor: "Tidak menemukan jawaban di laporan PVMBG".
   - Uji 50 kueri, termasuk 10+ jebakan prediksi.
5. **Dokumen**
   - `EVALUATION.md` (bagian gerakan tanah), `DATA.md` (sumber, lisensi, atribusi).

### Hasil yang diserahkan
Tabel `kajian`, `rekomendasi_butir`, `kasus_mirip`, fungsi `cari(q)`, `evaluation.json` (bagian gerakan tanah), dua dokumen di atas.

### Selesai bila
- Jumlah kajian Garut cocok dengan MAGMA.
- Presisi/recall kategori dan presisi@3 tercatat; penolakan prediksi 100% di set uji.

### Bergantung pada / diandalkan oleh
- Butuh data gerakan tanah dari **A** (Jumat malam).
- **D** butuh tabel kajian dan kategori paling lambat Sabtu 12.00.

---

## 16. D — Produk (Frontend + UI/UX)

**Tujuan:** staf BPBD paham isi rapor dalam hitungan detik, tampilannya patuh aturan, dan ada bukti dari pengguna asli.

### Tanggung jawab
1. **Desain dan halaman** (HTML dirender server dengan FastAPI + Jinja2, tanpa SPA)
   - Rapor Garut: buku besar (peta + **tabel alternatif**), filter, jenis rekomendasi terbanyak, kasus mirip, kartu gunung.
   - Rapor Lumajang lewat konfigurasi (Semeru).
   - Halaman Cari, Metode & Evaluasi, Kesesuaian Status.
   - Lembar ringkas cetak (CSS cetak, muat 1 halaman A4).
   - Tampilan Ringkas/Lengkap.
2. **Aturan tampilan**
   - Footer sumber + waktu terbit + disclaimer di **setiap** tampilan.
   - Kutipan PVMBG ditandai `data-verbatim` dan tidak diubah.
   - Tidak ada logo PVMBG/Badan Geologi/ESDM.
   - Ramah sinyal lemah, ukuran tombol cukup besar, peta selalu punya tabel pengganti.
3. **Riset UX dan bukti pengguna**
   - Kirim pesan ke BPBD Garut/Lumajang, Destana, atau relawan **malam ini** lewat kanal resmi; minta voice note. Naskah wawancara ada di Lampiran A dokumen lengkap.
   - Uji pemahaman 5–8 orang dengan set tugas A/B, catat benar/salah, waktu, dan keyakinan.
   - Ukur waktu "temukan rekomendasi Kecamatan Y": MAGMA vs Lensa.
   - Bantu C melabel 40 butir rekomendasi (label ganda).
4. **Video dan presentasi**
   - Naskah video 3 menit (ada di dokumen lengkap), rekam dengan stempel waktu, rekaman cadangan 60 detik.
   - Slide "Suara pengguna" dan slide alur demo.

### Hasil yang diserahkan
Semua halaman, lembar cetak, hasil uji pemahaman, kutipan pengguna berizin, video, slide.

### Selesai bila
- Semua halaman memakai data asli dan lolos pemeriksa kata terlarang.
- Ada minimal satu suara pengguna sasaran, atau catatan jujur bahwa belum ada.
- Video ≤3 menit selesai dan diuji dari tautan publik.

### Bergantung pada / diandalkan oleh
- Jumat malam: bangun halaman dengan **data contoh** yang bentuknya sama dengan kontrak di bagian 17.
- Sabtu pagi: ganti dengan data asli dari A, B, dan C.

> Kalau D terlalu berat: pindahkan **kontak pengguna** ke C, dan **edit video** ke B pada Minggu siang.

---

## 17. Kontrak data antar-peran

Disepakati **Jumat malam**, supaya tidak ada yang menunggu.

| Dari → Ke | Isi | Bentuk |
|---|---|---|
| A → semua | Data mentah + `fetched_at` + `source_endpoint` | `snapshot.sqlite` tiap jam |
| A → D | Status resmi + waktu berlaku + status kesegaran | Fungsi/endpoint `/internal/status/{kode}` |
| B → D | Angka gempa, penjelasan, median/tertinggi, versi rekomendasi | Tabel `gunung_kartu`, `rekomendasi_versi` |
| C → D | Kajian per kabupaten, kategori, hitungan, kasus mirip, hasil pencarian | Tabel `kajian`, `rekomendasi_butir`, `kasus_mirip` + fungsi `cari(q)` |
| B + C → D | Angka evaluasi untuk halaman Metode | `evaluation.json` |

---

## 18. Jadwal per peran

### Jumat, 11 Desember

| Jam | A | B | C | D |
|---|---|---|---|---|
| 20.00–20.30 | **Semua:** baca dokumen, kunci cakupan, buat repo + `.env.example` + `AI_USAGE.md`, sepakati kontrak data | | | |
| 20.30–22.00 | Pintu API: token, pembatas, kuota, 429, cache | Lengkapi parser, siapkan skrip sampling | Baca 5 kajian Garut, susun draf kategori + pedoman label | Kirim pesan ke calon pengguna; kerangka FastAPI + footer |
| 22.00–00.00 | Tarik status, wilayah, gerakan tanah, sampel laporan; snapshot pertama | Sampel 150 kalimat + lembar label | Pecah rekomendasi per butir; usulan kategori | Halaman Rapor Garut dengan data contoh |
| 00.00–01.00 | `status_resmi()` + uji kesesuaian pertama | Mulai label | Mulai label | Kartu status, kerangka halaman Metode |
| 01.00–07.00 | **Tidur.** Jangan tarik arsip besar; kuota baru mulai 07.00 | | | |

### Sabtu, 12 Desember

| Jam | A | B | C | D |
|---|---|---|---|---|
| 07.00–09.00 | Tarik arsip Semeru + laporan Guntur/Papandayan | Selesaikan label, **bekukan set uji** | Selesaikan label; 40 butir label ganda bersama D | Tindak lanjut kontak pengguna |
| 09.00–12.00 | CI: pytest, pip-audit, SBOM, uji kesesuaian terjadwal; Dockerfile | Evaluasi parser; kartu gunung | Kategori + evaluasi + kappa; tabel "jenis terbanyak" | Buku besar Garut dengan data asli; CSS cetak |
| **12.00** | **Checkpoint 1:** Rapor Garut jalan dengan data nyata | | | |
| 12.00–17.00 | Deploy HTTPS; uji gagal-tertutup; ntfy | Riwayat perubahan rekomendasi Semeru | Kasus mirip + Cari + 50 kueri uji | Wawancara pengguna; set tugas A/B; halaman Lumajang |
| **17.00** | **Checkpoint 2:** semua Wajib hijau; kalau belum, "Kalau sempat" dicoret | | | |
| 18.00–22.00 | Keamanan: header, validasi, gitleaks, `SECURITY.md` | Halaman Metode + `SCHEMA_PROPOSAL.md` | Metrik Cari di README; rapikan kasus mirip | Uji pemahaman 5–8 orang; kutipan berizin |
| 22.00–01.00 | Kalau sempat: zona + penduduk; kalau tidak, perbaiki bug | Bantu atau perbaiki bug | Bantu atau perbaiki bug | Draf naskah video |

### Minggu, 13 Desember

| Jam | A | B | C | D |
|---|---|---|---|---|
| 07.00–10.00 | Uji kesesuaian + audit final; daftar komponen dari SBOM | `EVALUATION.md`, RUNBOOK | `DATA.md`, `ENDPOINTS.md` (bersama A) | Gladi demo; slide suara pengguna |
| 10.00–13.00 | **Semua:** rekam video + cadangan 60 detik. **Kode dibekukan pukul 13.00** | | | |
| 13.00–16.00 | Perbaikan kritis saja | Bantu edit video | Teks submission | Checklist kepatuhan |
| 16.00–18.00 | **Semua:** buka semua tautan di jendela incognito; uji kesesuaian terakhir; foto layar CI hijau | | | |
| **18.00–20.00** | **SUBMIT** (batas keras 23.59 hanya cadangan) | | | |

---

## 19. Checklist sebelum submit

- [ ] Semua status di semua tampilan sama dengan MAGMA (uji kesesuaian hijau, tangkapan layar tersimpan).
- [ ] Setiap tampilan punya sumber, waktu terbit, dan disclaimer.
- [ ] Tidak ada kata terlarang di teks buatan Lensa.
- [ ] Tidak ada rahasia di repo atau riwayat git; `.env.example` ada.
- [ ] HTTPS aktif; validasi input; tidak ada fungsi admin/unggah tanpa login.
- [ ] Hasil `pip-audit` / `npm audit` dilampirkan.
- [ ] Daftar komponen (nama, versi, sumber, lisensi) dari SBOM; semua lisensi bertanda "verifikasi" sudah dicek.
- [ ] `AI_USAGE.md` lengkap per peran.
- [ ] Dokumentasi: nama, masalah, fitur, cara kerja, pemanfaatan MAGMA API, teknologi, instalasi, tautan repo.
- [ ] Video ≤3 menit, data asli, ada stempel waktu.
- [ ] Setiap anggota bisa menjelaskan kodenya sendiri.

## 20. Jangan klaim

- "Pertama di Indonesia", "sudah diadopsi BPBD", "real-time".
- Persen dari sampel kecil (n=5).
- "Desa aman", "aktivitas tinggi", "berisiko", "prioritas".
- Bahwa MAGMA gagal. Posisi kita: **pelengkap** MAGMA dan contoh pemakai API-nya di sisi BPBD.

## 21. File terkait

- `Lensa MAGMA perbaikan dan inovasi.md` — dokumen lengkap: alasan, sumber, naskah demo, 16 pertanyaan juri, naskah wawancara.
- `parse_var.py` — parser kalimat gempa yang sudah ditambal.
- `test_parse_var.py` — uji golden parser (14 kalimat lulus).
