# Evaluasi — Peran B (Gunung Api dan Gerakan Tanah)

**Diperbarui:** 11 Desember 2026 · Angka mentah ada di `data/evaluation.json` (`gunung_api_parser`, `gunung_api_arsip`).
Bagian gerakan tanah diisi oleh peran C.

---

## 1. Apa yang diuji

Parser (`gunungapi/parse_var.py`) mengubah kalimat gempa di laporan aktivitas gunung api (VAR) MAGMA menjadi kolom terstruktur:

```
"4 kali gempa Vulkanik Dalam dengan amplitudo 5.8-38.9 mm, S-P 0.4-1.6 detik dan lama gempa 10-20 detik."
 → jenis=Vulkanik Dalam, jumlah=4, amp 5.8–38.9 mm, S-P 0.4–1.6 s, lama 10–20 s
```

Kolom yang dinilai: `jenis`, `jumlah`, `amp_min`, `amp_max`, `sp_min`, `sp_max`, `dur_min`, `dur_max`, `amp_dominan`, dan penanda `nihil` (misalnya "Kegempaan nihil").

**Gagal-aman:** parser menandai `yakin = False` kalau ada angka yang tidak terbaca, jenis tidak terbaca, atau nilai tidak wajar (min > maks, jumlah negatif). Dalam keadaan itu kartu **hanya menampilkan kalimat asli**, tidak menampilkan angka.

## 2. Data dan label

| | |
|---|---|
| Sumber | MAGMA API `var/filter`: 6 gunung (Semeru, Merapi, Guntur, Papandayan, Sinabung, Ili Lewotolok) × tahun 2015–2026, satu jendela 3 hari acak per tahun (seed 20261211) |
| Cakupan nyata | Semua jendela 2015 kosong. Arsip VAR di API baru tersedia mulai 2016 (Sinabung) dan untuk sebagian besar gunung mulai 2018–2021. Sampel mencakup **46 strata gunung × tahun, 2016–2026** |
| Pemilihan | 150 kalimat unik, round-robin antar strata (seed 150) |
| Pembagian | **50 pengembangan + 100 uji akhir** (acak) |
| Pelabelan | Setiap kalimat mentah dibaca dan dilabeli tanpa melihat keluaran parser (`data/labels/label_*.tsv`) |
| Pembekuan | `label_test.tsv` dibekukan dengan SHA-256 `b07b26ff…a3e56d` (`FROZEN_TEST.sha256`) **sebelum** parser dijalankan pada set uji. `evaluate.py` menolak berjalan kalau hash berubah |

Sebaran set uji per gunung: Guntur 20, Sinabung 21, Merapi 18, Ili Lewotolok 16, Papandayan 14, Semeru 11.

## 3. Hasil

### 3.1 Uji akhir (100 kalimat, dibekukan, dijalankan sekali)

| Kolom | Benar / dikeluarkan / label terisi | Presisi | Recall | CI 95% (Wilson) |
|---|---|---|---|---|
| jenis | 99 / 99 / 99 | 1,00 | 1,00 | 0,963–1,00 |
| jumlah | 99 / 99 / 99 | 1,00 | 1,00 | 0,963–1,00 |
| amp_min, amp_max | 96 / 96 / 96 | 1,00 | 1,00 | 0,962–1,00 |
| sp_min, sp_max | 53 / 53 / 53 | 1,00 | 1,00 | 0,932–1,00 |
| dur_min, dur_max | 97 / 97 / 97 | 1,00 | 1,00 | 0,962–1,00 |
| amp_dominan | 2 / 2 / 2 | 1,00 | 1,00 | **0,34–1,00** |
| nihil | 1 / 1 / 1 | 1,00 | 1,00 | **0,21–1,00** |

- **Kalimat benar di semua kolom: 100 dari 100** (CI 95%: 0,963–1,00).
- **Salah baca diam-diam: 0**. Artinya tidak ada kolom yang dikeluarkan parser dengan status "yakin" padahal nilainya salah.
- Kalimat yang ditandai tidak yakin: 0.

Set pengembangan juga 50 dari 50 benar. Satu-satunya perubahan parser yang dipicu data adalah penanganan "Kegempaan nihil". Bentuk ini ditemukan saat memeriksa seluruh 1.104 kalimat sampel **sebelum** sampel dibagi menjadi set pengembangan dan uji.

### 3.2 Seluruh arsip yang ditarik (tanpa label)

Parser dijalankan pada **13.000 kalimat unik** (Semeru 10.262, Papandayan 1.202, Guntur 768, Sinabung 340, Merapi 242, Ili Lewotolok 186).

- **13.000 dari 13.000** terbaca "yakin" (tidak ada angka yang tertinggal), dan 1 di antaranya kalimat "nihil".
- **Tidak ada jenis gempa baru** di luar kamus. Ada 17 jenis yang muncul, dari Tektonik Jauh (2.597) sampai Awan Panas Letusan (1).
- "Yakin" berarti tidak ada angka yang tertinggal, **bukan** jaminan benar. Kebenaran diukur di bagian 3.1.

## 4. Cara membaca hasil ini (jujur)

1. **Tugasnya mudah, dan itu wajar.** Kalimat VAR tampaknya dibuat dari template. Angka 100% di sini berarti parser cocok dengan template yang ada sekarang, bukan berarti parser tahan terhadap teks bebas.
2. **Kolom jarang punya ketidakpastian besar.** `amp_dominan` (n=2) dan `nihil` (n=1) memiliki CI yang lebar. Di seluruh arsip, format tremor dengan "dominan" hanya muncul di 9 kalimat Ili Lewotolok (2021–2022).
3. **Label dibuat oleh asisten AI** (Claude), dengan membaca kalimat mentah tanpa melihat keluaran parser. Karena penulis parser dan pelabel berasal dari sistem yang sama, kesalahannya bisa berkorelasi. **Tindak lanjut wajib:** anggota B meninjau ulang minimal 30 label acak dan mencatat jumlah ketidaksepakatan di sini.
   **Hasil tinjauan (12 Des 2026):** anggota B meninjau 30 dari 150 label (sampel acak, seed 12), membaca kalimat lebih dulu lalu labelnya: **30 setuju, 0 tidak setuju** (selang Wilson 95% untuk proporsi label
   benar 0,89–1,00). Batasannya: yang ditinjau 30 label, bukan seluruh 150, jadi 120 label lain tetap hanya berlabel AI;
   peninjau melihat label ketika menilai (bukan pelabelan buta ulang), sehingga bisa terpengaruh label yang tersedia;
   dan satu orang meninjau. Lembar: `data/labels/review_gempa.xlsx`.
4. **Hasil dibatasi pada 6 gunung.** Gunung lain mungkin memakai format berbeda. Audit arsip sudah mencakup 13.000 kalimat, tetapi 79% di antaranya dari Semeru.
5. **Format bisa berubah.** Kalau PVMBG mengubah template, gagal-aman akan menandai kalimat sebagai "tidak yakin" alih-alih menebak. Ini diuji di `tests/test_parse_var.py::test_gagal_aman`.

## 5. Temuan kualitas data sumber

Temuan ini **tidak diubah** oleh Lensa. Teks asli tetap ditampilkan apa adanya.

| Temuan | Jumlah | Contoh |
|---|---|---|
| S-P lebih panjang dari lama gempa (kemungkinan nilai tertukar di sumber) | 8 kalimat | "1 kali gempa Vulkanik Dalam dengan amplitudo 24.0 mm, S-P 16.0 detik dan lama gempa 2.2 detik." |
| Amplitudo kosong | 3 dari 150 berlabel (Papandayan 2025) | "dengan amplitudo  mm, S-P 6.6 detik" → amplitudo dibiarkan kosong, tidak ditebak |
| Skala MMI di dalam nama jenis | 28 dari 29 kalimat "Terasa" di arsip | "2 kali gempa Terasa, skala MMI III dengan …" → jenis = Terasa; skala MMI belum diambil sebagai kolom |
| Urutan kalimat berbeda antar-endpoint | — | `var/SMR` dan `var/SMR/{noticenumber}` untuk laporan yang sama mengembalikan kalimat gempa dalam urutan berbeda |

## 6. Kartu gunung

Sesuai panduan v3.5, **statistik pembanding angka gempa (median dan nilai tertinggi) dicoret** dan tidak dihitung lagi. Kartu sekarang hanya menampilkan kalimat gempa asli dari laporan terbaru beserta penjelasan istilahnya. Parser dipakai hanya untuk mengenali jenis gempa supaya penjelasan istilah yang tepat bisa dicari. Uji `test_build_kartu.py::test_tanpa_statistik_pembanding` memastikan kata "median", "tertinggi", dan "rata-rata" tidak muncul di kartu.

## 7. Riwayat perubahan rekomendasi (Q4)

Metode: teks dinormalisasi (spasi dan huruf besar/kecil) **hanya untuk membandingkan**. Diff dilakukan per kata dengan `difflib`. Entitas yang diekstrak dan disorot adalah jarak (km/meter), sektor/arah, dan nama sungai (Besuk/Kali/Sungai …).

Hasil untuk Semeru (arsip tersambung sejak 28 Jun 2024, ditambah sampel lebih lama): **10 teks unik dalam 127 segmen**.

| # | Pertama muncul | Perubahan entitas dari teks sebelumnya | Catatan |
|---|---|---|---|
| 3 | 2022-08-01 | + 13 km, 17 km, 500 meter; + Besuk Bang/Kembar/Sat | Masih muncul di laporan berstatus Level 2 sampai 22 Feb 2025 |
| 4 | 2024-07-15 | − 17 km, 5 km; + 3 km, 8 km | Muncul bersamaan dengan perubahan level 3 → 2 |
| 7 | 2025-10-16 | 3 km → 2.5 km | |
| 8 | 2025-11-19 | + 20 km | Laporan berstatus Level 4 |
| 9 | 2025-11-29 | 20 km → 13 km, 17 km, 5 km | Laporan berstatus Level 3 |
| 10 | 2026-11-12 | Tidak ada perubahan entitas (susunan kalimat) | Versi saat ini |

**Temuan:** antara Juli 2024 dan Februari 2025, laporan harian Semeru **berganti-ganti** antara teks #3 dan #4. Teks #3 adalah rekomendasi jarak 13/17/5 km, dan teks #4 adalah rekomendasi 3/8 km. Keduanya muncul pada laporan yang sama-sama berstatus Level 2, berselang 1–2 hari, dalam 55 segmen. Lensa tidak menafsirkan mana yang benar. Lensa menampilkan kedua teks apa adanya dengan penanda "berganti-ganti" (`rekomendasi_versi_unik.berganti_ganti`). Pola serupa ada di Guntur dan Papandayan (2–3 teks unik, berganti-ganti sejak Februari 2026, tanpa perubahan jarak).

### 7.1 Validasi ekstraksi entitas

**Data:** 32 teks rekomendasi unik dari 6 gunung (`data/labels/rekomendasi_unik.jsonl`), dilabeli tanpa melihat keluaran ekstraktor.
- **Pengembangan (15 teks):** Semeru, Guntur, Papandayan. Dipakai untuk menyetel pola.
- **Uji akhir (17 teks):** Sinabung, Ili Lewotolok, Merapi. Gunung ini **tidak** dipakai saat menyetel, jadi uji ini sekaligus mengukur kemampuan pada gunung lain. Label dibekukan dengan SHA-256 `f737beee…5189d87` (`FROZEN_ENTITAS_TEST.sha256`).

**Tinjauan manusia atas label (12 Des 2026):** anggota B meninjau 20 dari 32 teks (10 dari set pengembangan, 10 dari set uji),
membaca teks lebih dulu lalu labelnya (jarak, arah, sungai): **20 setuju, 0 tidak setuju** (selang Wilson 95% untuk proporsi teks
berlabel benar 0.84–1,00). Batasannya: 12 teks lain belum ditinjau; peninjau melihat label ketika menilai; satu orang meninjau.
Tinjauan ini menilai **label**, bukan program; kesalahan program pada Merapi R08 ("Dan Putih") di bawah tetap berlaku. Lembar: `data/labels/review_entitas.xlsx`.

**Definisi label:**
- jarak: semua jarak bersatuan km atau meter
- arah: arah mata angin setelah kata "sektor", "sektoral", "bagian", atau "arah"; gabungan seperti "selatan-tenggara" dipecah
- sungai: nama sungai tanpa awalan Sungai/Kali; "Besuk X" dipertahankan sebagai nama

**Hasil uji akhir (dijalankan sekali; angka resmi):**

| Entitas | TP / FP / FN | Presisi (CI 95%) | Recall (CI 95%) |
|---|---|---|---|
| Jarak | 37 / 0 / 0 | 1,00 (0,906–1,00) | 1,00 (0,906–1,00) |
| Arah | 43 / 0 / 0 | 1,00 (0,918–1,00) | 1,00 (0,918–1,00) |
| Sungai | 20 / 1 / 1 | 0,952 (0,773–0,992) | 0,952 (0,773–0,992) |

**16 dari 17 teks tepat di semua entitas.** Satu-satunya kesalahan ada di Merapi (R08): pada "sungai Gendol, Kuning, … Bebeng, **Dan** Putih", kata sambung "Dan" yang ditulis kapital terbaca sebagai nama sungai, sehingga "Putih" terlewat.

**Perbaikan pasca-uji:** pola nama sekarang mengecualikan "Dan". Setelah perbaikan, set uji menjadi 17/17, tetapi angka ini **tidak** dihitung sebagai akurasi karena set uji sudah terlihat. Angka resmi tetap 16/17, dan `evaluate_entitas.py` menolak menimpanya (`uji_akhir_terkini` dicatat terpisah).

**Batasan:** n kecil (17 teks), dan pelabelnya sama dengan penulis ekstraktor (Claude). Nama sungai tanpa awalan Besuk/Sungai/Kali (misalnya hanya "Curah Lengkong") belum dikenali. Angka yang bukan jarak (frekuensi radio, nomor telepon, tanggal) sudah diuji tidak terbaca sebagai jarak.

### 7.2 Bentuk dan makna jarak, sasaran (`ekstraksi_rekomendasi.py`, tabel `rekomendasi_field`) — skema v2

Setiap angka jarak diberi **dua penanda terpisah**, karena "3 km ke arah Sungai Woro" dan "radius 3 km dari puncak" berbeda wilayahnya, sedangkan "larangan beraktivitas" dan "potensi bahaya" berbeda maknanya:

| Penanda | Nilai | Contoh |
|---|---|---|
| **bentuk** | `radius` | "radius 5 Km dari kawah/puncak" (semua arah) |
| | `sektoral` | "sektor tenggara … sejauh 13 km"; "Sungai Gendol 5 km" pada sektor yang disebut sebelumnya |
| | `sempadan_sungai` | "500 meter dari tepi sungai" |
| | `tidak_dinyatakan` | "perluasan awan panas hingga jarak 17 km dari puncak" (bahaya tanpa bentuk eksplisit) |
| **makna** | `larangan` | "tidak beraktivitas dalam …" |
| | `potensi_bahaya` | "Potensi bahaya … sejauh maksimal 5 km", "dapat menjangkau radius 3 km" |
| | `pembolehan` | "dapat beraktivitas seperti biasa di luar radius 3 km" |
| | kosong | teks tidak menyatakannya |

Tambahan per angka: `sektor` (nama arah), `sungai` (daftar nama), `batas` ("maksimal"). Sektor berlanjut ke sungai berikutnya dalam kalimat yang sama dan tidak melompati batas kalimat. Skema v1 memakai satu label (`jangkauan_bahaya`) yang mencampur keduanya. Alasan perubahan ada di bagian "Riwayat v1" di bawah.

**Sasaran** adalah pihak yang disapa rekomendasi, dicocokkan dengan kamus tetap (masyarakat, penduduk, pengunjung, wisatawan, pendaki, pedagang, pengelola wisata, pelaku wisata, pemerintah daerah, BPBD).

**Gagal-tertutup per butir:** kalau bentuk tidak dapat ditentukan, butir ditandai `yakin = 0` dan tidak boleh ditampilkan sebagai angka terstruktur. Kalimat asli tetap tampil. Makna boleh kosong tanpa menyembunyikan butir.

**Protokol v2:**
- *Pengembangan:* 32 teks R01–R32 (84 butir). Semuanya pernah dilihat sebelumnya. Label Merapi (R08, R11, R12) mengikuti tinjauan manusia.
- *Uji beku:* 24 teks N01–N24 (32 butir) dari **23 gunung lain** yang belum pernah dipakai (Awu, Banda Api, Bromo, Dempo, Dukono, Gamkonora, Gamalama, Ibu, Iya, Karangetang, Kerinci, Anak Krakatau, Lokon, Lewotobi Laki-laki, Marapi, Anak Ranakah, Raung, Rinjani, Sangeangapi, Slamet, Soputan, Sorikmarapi, Tambora). Ditarik 12 Des 2026 (satu panggilan per gunung). Label ditulis **sebelum ekstraktor v2 ditulis**, lalu teks dan label dibekukan dengan SHA-256 (`FROZEN_KONTEKS_V2_TEST.sha256`; waktu pembekuan tercatat di file itu). Ekstraktor disetel hanya pada set pengembangan.

**Hasil:**

| Set | Butir | Benar (nilai + bentuk + makna) | Abstain | **Salah diam** | Sasaran presisi / recall |
|---|---|---|---|---|---|
| Pengembangan (disetel di sini) | 84 | 84 | 0 | 0 | 95/95 · 95/95 |
| **Uji beku (angka resmi)** | 32 | **32 (100%; CI 95% 89–100%)** | 0 | **0 (CI 95% 0–11%)** | 87/87 · 87/87 |

**Baca angka uji dengan hati-hati.** Set uji ini mudah: 25 dari 32 butir adalah `radius` + `larangan`, 5 `sektoral` + `larangan`, dan masing-masing satu `radius` + `potensi_bahaya` dan `radius` tanpa makna. **Pola Merapi** (sektor per sungai, "maksimal", bahaya per sektor) **tidak ada di set uji**; pola itu hanya diuji di set pengembangan, yang disetel agar cocok. Jadi 32/32 membuktikan bahwa teks rekomendasi bergaya "radius X km" terbaca benar pada gunung baru. Angka itu **tidak** membuktikan bahwa sektor, sungai, atau potensi bahaya terbaca benar pada teks yang belum pernah dilihat. Untuk itu butuh teks uji baru yang rumit, misalnya laporan Merapi atau Semeru bulan-bulan berikutnya.

Kolom `sektor`, `sungai`, dan `batas` **belum punya label** dan belum dihitung akurasinya. Mereka hanya dijaga uji unit pada Merapi R08/R11 dan Semeru R32 (`tests/test_ekstraksi_rekomendasi.py`). Satu hal diketahui: nama sungai "Dan Putih" pada R08 dibaca sebagai "Putih" (kata sambung dibuang).

**Riwayat v1 (arsip).** Skema v1 punya empat label dengan satu kolom `konteks`. Pada uji beku v1 (Sinabung, Lewotolok, Merapi; 46 butir) hasilnya 36 benar, 5 disembunyikan, 5 salah diam, semuanya di Merapi. Aturan perbaikan pasca-uji ("butir yang dibuka *Potensi bahaya* = `jangkauan_bahaya`") dibuat agar cocok dengan label saya sendiri. Tinjauan manusia pada 12 Des 2026 menunjukkan label itu keliru: untuk R11 dan R12 empat angka pertama berbentuk `sektoral` dan "radius 3 km dari puncak" berbentuk `radius`. Ekstraktor sebelum diperbaiki ternyata lebih dekat ke jawaban benar daripada label saya. Karena itu:
- Skema `jangkauan_bahaya` dibuang dan diganti `bentuk` + `makna`; aturan pasca-uji dihapus.
- Angka v1 (36/46; 46/46 pasca-uji) **tidak boleh dipakai sebagai akurasi**. Berkas label v1 (`konteks_dev.tsv`, `konteks_test.tsv`, hash beku v1) dibiarkan utuh sebagai arsip, dan hasilnya tersimpan di `evaluation.json` pada kunci `gunung_api_konteks_rekomendasi`.
- Set uji v1 sudah pernah dilihat, jadi tidak lagi bisa menjadi uji buta. Itu sebabnya set uji v2 memakai gunung baru.

**Batasan:** n kecil (24 teks uji, 32 butir). Pelabel dan penulis ekstraktor sama (Claude), dengan satu tinjauan manusia atas label Merapi dari pihak luar tim B. Batas antara `sektoral` dan `radius` pada kalimat seperti "radius 1 km dari pulau baru di sektor barat laut dan tenggara" (N12) bisa diperdebatkan; saya memberi label `radius`. Untuk gunung baru, tampilkan angka terstruktur hanya setelah teksnya diperiksa manusia.

### 7.3 Jejak untuk tujuh gunung (P5)

Riwayat versi rekomendasi dibangun untuk Semeru, Merapi, Marapi, Awu, Ili Lewotolok, Guntur, dan Papandayan dengan
pipeline yang sama (hash teks setelah normalisasi spasi, diff per kata, perubahan jarak/arah/sungai). Merapi dan Awu
dipilih karena berstatus Level III saat data ditarik; Marapi karena kasus di panduan; Lewotolok karena laporannya rutin.

| Gunung | Arsip menerus sejak | Laporan | Versi unik | Catatan |
|---|---|---|---|---|
| Semeru | 2022-08-01 | 2.541 | 10 | ada celah arsip sebelum 2022 |
| Merapi | 2025-11-29 | 1.851 | 27 | sering berganti-ganti antar versi |
| Marapi | 2025-11-16 | 390 | 5 | radius larangan 3 km, lalu 4,5 km (19 Apr 2026), kembali 3 km (23 Apr 2026) |
| Awu | 2026-05-24 | 405 | 2 | arsip dimulai saat status naik; larangan 4 km menjadi 3 km |
| Ili Lewotolok | 2025-11-30 | 570 | 10 | jarak berubah antara 2, 2,5, dan 3 km |
| Guntur | 2021-05-14 | 400 | 2 | |
| Papandayan | 2021-07-07 | 418 | 3 | ada celah arsip |

- **Yang diuji:** pembentukan versi dan diff adalah proses deterministik dan diuji dengan uji unit. Perubahan Marapi
  3 → 4,5 → 3 km diperiksa langsung terhadap teks aslinya. Akurasi ekstraksi jarak/bentuk/makna pada gunung-gunung ini
  **tidak** diukur terpisah; angka akurasinya hanya yang ada di §7.2 (uji beku pada 23 gunung lain).
- **Batas arsip:** "arsip menerus sejak" adalah awal rentang tanpa celah lebih dari dua hari. Laporan lebih lama hanya
  titik sampel dan tidak boleh dibaca sebagai riwayat lengkap. Awu hanya punya arsip sejak Mei 2026.
- **Kejadian di penarikan:** satu penarikan Lewotolok sempat gagal di tengah (`ReadTimeout`) sehingga riwayatnya sempat
  hanya 7 versi dari titik sampel; setelah diulang menjadi 10 versi dari arsip menerus. Ringkasan per gunung
  (`gunungapi.jejak.ringkasan_jejak`) membawa `arsip_menerus_sejak` supaya batas ini selalu terlihat.
- **Tanggal versi** adalah tanggal laporan MAGMA pertama yang memuat teks itu, bukan tanggal PVMBG memutuskannya.

## 8. Cek titik dan feed (uji perilaku)

Kedua fitur ini tidak mengekstrak informasi baru. Fungsinya hanya meneruskan data PVMBG apa adanya, jadi yang diuji adalah **perilaku aman**, bukan akurasi:

| Perilaku | Uji |
|---|---|
| Cek titik: API mati atau HTTP 500 → "belum dapat diperiksa", tidak pernah "tidak ada zona" | `test_cek_titik.py::test_api_mati_…` |
| Cek titik: path file internal server dan angka level status (`STSAPI`) dari layer peta tidak pernah tampil | `test_krb_path_…`, `test_garek_angka_status_…` |
| Cek titik: teks yang terpotong di sumber peta ditandai | `test_garek_…` |
| Cek titik: koordinat di luar Indonesia atau bukan angka ditolak; urutan bbox lon,lat | `test_validasi_…`, `test_bbox_…` |
| Feed: jalankan pertama tidak mengirim notifikasi untuk entri lama | `test_feed_cap.py::test_jalankan_pertama_…` |
| Feed: VEN baru dikirim tepat sekali; VONA dan CAP non-Actual tidak dikirim | `test_entri_ven_baru_…`, `test_hanya_ven_actual_…` |
| Feed: isi pesan = kutipan CAP + tautan + atribusi; poligon CAP ditukar ke (lon, lat) | `test_pesan_…`, `test_parse_cap_…` |
| Feed: XML dengan DOCTYPE/entitas ditolak (defusedxml) | `test_xml_berbahaya_ditolak` |

Uji langsung 11 Des 2026: tiga titik (Garut, Besuk Kobokan Semeru, Jakarta) × tiga lapisan memberi hasil sesuai peta. Feed mencatat 50 entri (25 VEN, 25 VONA) pada jalankan pertama tanpa mengirim apa pun, dan jalankan kedua tidak menemukan entri baru.

## 9. Gerakan tanah: kualitas data kajian (W4)

Seluruh 214 kajian ditarik pada 11 Des 2026 (15 halaman daftar + 214 detail; total panggilan hari itu 533 dari 5.000).

| Temuan | Angka | Penanganan Lensa |
|---|---|---|
| Kolom wilayah (provinsi/kabupaten/kecamatan) kosong di API | 176 dari 214 | Wilayah dibaca dari **judul** ("… Kecamatan X, Kabupaten Y, Provinsi Z"); asal dicatat di `wilayah_sumber`. Hasilnya 212 terisi; 2 tanpa nama kabupaten dibiarkan kosong |
| Filter kabupaten API hanya menemukan kajian yang kolom wilayahnya terisi | Garut: **5 lewat filter API, 18 setelah judul dibaca** | Sebaran dihitung dari tabel `kajian`, bukan dari filter API |
| Koordinat 0,0 sebagai pengisi | 16 | Ditolak; alasan di `koordinat_catatan` |
| Koordinat di luar Indonesia (bujur 47–48°, Pidie Jaya) | 2 | Ditolak; tidak dikoreksi |
| Koordinat valid | **20 dari 214** | `kajian_sekitar()` hanya bisa memakai 20 kajian ini; catatan itu ikut di setiap respons |
| Rekomendasi di field `rekomendasi` | 40 | Dipakai apa adanya |
| Rekomendasi tertanam di deskripsi | 137 | Bagian dipotong dari judul bagian terakhir ("Rekomendasi Teknis", "Kesimpulan dan Rekomendasi", …) sampai penutup ("Demikian …", "… dapat diunduh …", "Foto N") |
| Rekomendasi tidak dapat dipotong | 37 | `rekomendasi_teks` kosong → tampilkan tautan ke laporan lengkap |
| Kajian **lahan relokasi** (judul memuat relokasi/huntap) | 34 | Ditandai `lahan_relokasi = 1` supaya tidak tercampur dengan kajian kejadian |

**Sebaran (pembanding kabupaten):** Garut 18 kajian (13 kejadian, 5 lahan relokasi), Bandung Barat 16, Cianjur 16, Sukabumi 12, Banjarnegara 9. Total 73 kabupaten/kota, rentang Juni 2023 – November 2026. Angka ini adalah jumlah **kajian yang ada di API**, bukan jumlah kejadian gerakan tanah.

**Zona resmi di satu titik:** pada titik uji di Garut selatan, ZKGT memberi kelas "Menengah", sedangkan lapisan prakiraan Desember 2026 memberi "Tinggi". Titik itu berada di tepi poligon, dan GetFeatureInfo dengan toleransi piksel bisa mengembalikan zona tetangga. Kedua lapisan ditampilkan terpisah dengan nama lapisannya, tidak digabung, dan tidak ditafsirkan.

**Pemotongan rekomendasi belum punya set berlabel.** Pemeriksaan baru visual pada sampel acak. Uji perilakunya (potong sampai penutup, gagal-tertutup tanpa judul bagian) ada di `tests/test_gerakantanah.py`.

## 9b. Kasus mirip (P1) dan gazetir desa (P8)

### Kasus mirip: BM25 vs multilingual-e5-small
- **Yang dibandingkan:** bagian kejadian kajian (judul "Situasi", "Faktor Penyebab", atau "Mekanisme" sampai sebelum
  Rekomendasi/Kesimpulan, maksimal 1.800 karakter), bukan rekomendasinya. Kandidat selalu dari kabupaten/kota lain.
- **Korpus:** 115 dari 214 kajian (41 kabupaten/kota, 13 lahan relokasi). Sisanya sengaja dikeluarkan karena bukan
  laporan kejadian (zonasi, potensi bencana, kajian lahan relokasi tanpa bagian kejadian) atau tidak punya teks
  rekomendasi. Kajian yang dikeluarkan menerima `status: tidak_tersedia`, bukan daftar kosong.
- **Kriteria nilai** ditulis sebelum melihat hasil (di kepala `gerakantanah/kasus_mirip_eval.py`): 1 jika jenis gerakan
  tanah sama dengan pemicu atau setting yang sebanding sehingga rekomendasi PVMBG-nya layak dibaca; selain itu 0.
- **Protokol:** 15 kueri (seed 12; semua kajian Garut yang ada di korpus dulu, lalu acak). Top-3 kedua metode digabung
  dan diacak jadi 74 pasang, metode disembunyikan dari penilai. Dua penilai mengisi `nilai_1` dan `nilai_2`
  sendiri-sendiri. Presisi@3 menghitung kandidat relevan hanya bila **kedua** penilai setuju. Selang kepercayaan
  bootstrap atas kueri; kesepakatan dilaporkan sebagai kappa Cohen.
- **Hasil (12 Des 2026, dua penilai manusia, masing-masing menilai 74 pasang sendiri-sendiri):**

  | Metode | Presisi@3 | Selang kepercayaan 95% (bootstrap atas 15 kueri) |
  |---|---|---|
  | BM25 | 0,689 | 0,556–0,822 |
  | multilingual-e5-small | 0,756 | 0,600–0,889 |

  - **Kesepakatan dua penilai:** 90,5% pasangan sama; kappa Cohen **0,757** (baik).
  - **Kedua selang saling tumpang tindih**, jadi kesimpulan yang jujur adalah **kedua metode setara pada 15 kueri**. Selisih
    0,07 tidak cukup untuk menyebut e5 lebih baik. Jangan menulis "e5 lebih akurat".
  - Presisi dihitung ketat: kandidat dianggap relevan hanya bila **kedua** penilai memberi 1.
  - Pada beberapa kueri hasilnya rendah (0,33 berarti satu dari tiga kandidat relevan), baik untuk BM25 maupun e5.
  - Presisi@3 di sini artinya tiga kajian pertama yang diusulkan; bukan ukuran bahwa rekomendasi kajian lain berlaku
    di lokasi kueri.
  - Identitas dua penilai dicatat tim di lembar serah-terima (nama tidak ditulis di repo).
- **Yang sudah teramati:** kedua metode menghasilkan daftar berbeda (irisan top-3 hanya 16 dari 45), jadi
  perbandingannya bermakna. Pada satu kueri Garut, kandidat teratas kedua metode berasal dari Cianjur dan Brebes dan
  mencampur jenis rayapan dengan longsoran, sehingga penilaian manusia memang perlu.
- **Batasan yang jujur:** 15 kueri adalah sampel kecil; selang kepercayaan akan lebar. Skor e5 sangat rapat
  (0,94–0,96), jadi angka skor tidak boleh ditampilkan sebagai "tingkat kemiripan" kepada pengguna.

### Gazetir desa
- **Sumber:** `db/wilayah.sql` dari cahyadsn/wilayah, lisensi MIT, mengikuti Kepmendagri No 300.2.2-2138 Tahun 2025
  (nomor diambil dari kepala berkas). Termuat 38 provinsi, 514 kabupaten/kota, 7.285 kecamatan, 83.762 desa.
- **Titik acuan desa (sebagian):** dataset kode wilayah tidak memuat koordinat, jadi titik diambil dari node OpenStreetMap
  `place=village|hamlet|suburb` di dalam batas administratif Kabupaten Garut (437 node). Pencocokan: (1) lewat tag `ref`
  berisi kode wilayah, dengan pengaman kemiripan nama (139 desa, tidak ada yang ditolak); (2) lewat nama persis yang unik
  di dalam kabupaten (116 desa). **255 dari 442 desa Garut punya titik; 187 belum** (`titik_status` "belum_tersedia", tidak
  ditebak dan tidak diganti titik tengah kecamatan). Semua titik jatuh di dalam rentang koordinat Garut, tetapi **akurasi
  letak titik belum diperiksa satu per satu**; titik OSM desa adalah titik acuan, bukan batas desa.
- **Belum ada set berlabel** untuk akurasi pencarian nama. Yang ada baru uji perilaku (nama ganda, apostrof, salah
  ketik, gagal-tertutup).

## 9c. Kategori tindakan bantu (P4)

- **Apa ini:** teks rekomendasi tiap kajian dipecah per butir (satu butir per baris), lalu tiap butir diberi nol sampai
  beberapa kategori oleh aturan kata kunci. Ada 10 kategori (relokasi; larangan atau pembatasan membangun; drainase dan
  air; perkuatan lereng; vegetasi; kewaspadaan dan pemantauan saat hujan; sosialisasi dan rambu; kajian lanjutan;
  penanganan darurat dan infrastruktur; kelayakan lahan relokasi). Hasilnya selalu berlabel "Kategori bantu Lensa, bukan
  klasifikasi resmi PVMBG", disajikan sebagai hitungan "x dari N butir" dan "y dari M kajian", dan tidak dijadikan peringkat
  kepentingan. Teks butir tetap ditampilkan apa adanya.
- **Data:** 2.692 butir dari 177 kajian, 208 di antaranya pengantar (baris berakhiran titik dua dan sejenisnya) yang tidak
  dihitung. Garut: 192 butir dari 15 kajian (3 dari 18 kajian Garut tidak punya teks rekomendasi). Pembanding: 2.259 butir
  dari 160 kajian di kabupaten/kota lain, digabung.
- **Protokol:** pengembangan = 70 butir acak dari kabupaten selain Garut. Uji = 110 butir Garut (seed 12) dari 9 kajian yang
  belum dibaca saat aturan dirancang; enam kajian Garut yang sempat dibaca dikeluarkan dari uji. Label (multi-label, `-`
  untuk butir yang bukan tindakan) ditulis dan di-hash (`FROZEN_BUTIR_TEST.sha256`) sebelum aturan dijalankan pada butir
  mana pun. Aturan disetel hanya pada set pengembangan. Uji resmi dijalankan sekali; tidak ada penyetelan sesudahnya.
- **Hasil pengembangan** (sudah disetel, jadi optimistis): presisi 64 dari 73 pemberian, recall 64 dari 67 label.
- **Hasil uji resmi (107 butir; 3 dari 110 kemudian dikenali sebagai pengantar dan dikeluarkan):**
  presisi **108 dari 134** pemberian kategori (selang 95% Wilson 0,73–0,86); recall **108 dari 120** label (0,83–0,94);
  kategori persis sama pada 76 dari 107 butir; butir tanpa kategori dikenali benar pada 16 dari 18.
- **Kelemahan yang diketahui (jangan dipakai di luar konteks ini):**
  - `larangan_membangun`: 11 pemberian salah dari 33 (kata seperti "sepadan" dan "lahan basah" muncul di butir yang
    isinya hal lain); `drainase_air`: 7 salah dari 29 (kata "limpasan" atau "saluran" di butir tentang vegetasi atau sungai).
  - `kelayakan_lahan`: hanya 7 dari 13 label tertangkap; `kajian_lanjutan`: 3 dari 6.
  - Akibatnya hitungan kategori Garut cenderung **melebih-lebihkan** larangan_membangun dan drainase_air, dan
    **menyepelekan** kelayakan_lahan dan kajian_lanjutan. Karena itu angka disajikan sebagai perkiraan otomatis berlabel.
  - Pembanding berisi banyak butir yang bukan tindakan (keterangan gambar, uraian geologi) sehingga `tidak_terkategori`
    di sana besar (647 dari 2.259). Perbandingan Garut dengan pembanding hanya layak dibaca kasar.
- **Batasan label:** semua label dibuat oleh asisten AI. Penulis label juga membaca teks butir uji ketika melabeli (sebelum
  aturan dijalankan), jadi uji ini tidak "buta" terhadap penulisnya; yang terjaga adalah urutan (label lebih dulu,
  aturan kemudian), penyetelan hanya di set pengembangan, dan hash set uji. Beberapa label subjektif (misalnya apakah
  "penutupan retakan" masuk perkuatan lereng atau drainase).
- **Kappa (12 Des 2026):** penilai kedua manusia menandai 45 butir tanpa melihat label AI. Atas 450 keputusan biner
  (45 butir × 10 kategori): kesepakatan **98,4%**, kappa Cohen **0,921** (sangat baik). Selisih hanya 7 keputusan.
  - **Selisih menumpuk di kategori yang memang lemah:** `drainase_air` 3 (AI menandai, manusia tidak), `kelayakan_lahan`
    2 (AI menandai, manusia tidak), `larangan_membangun` 1 dan `sosialisasi_rambu` 1 (manusia menandai, AI tidak). Ini
    searah dengan temuan uji beku di atas: aturan cenderung melebih-lebihkan drainase_air dan kelayakan_lahan.
  - **Cara membaca kappa ini dengan hati-hati:** sebagian besar keputusan adalah "tidak termasuk kategori" (hanya 51 dari
    450 keputusan bernilai ya menurut AI, 48 menurut manusia; sekitar satu kategori per butir), sehingga kesepakatan dan
    kappa atas keputusan biner cenderung terdongkrak. Ukuran yang lebih keras: dari 53 keputusan "ya" yang ditandai
    salah satu pihak, 46 ditandai keduanya. Angka ini **bukan** kesepakatan atas "kategori utama" per butir. Hanya 45
    butir yang dinilai ulang (dari 110 butir uji).
  - **Penilai kedua satu orang.** Lembarnya tidak memuat label AI, tetapi penilai mengikuti definisi kategori yang ditulis dari
    kebiasaan pelabelan AI. Kategori tetap diperlakukan sebagai perkiraan otomatis berlabel.

## 9d. Data OpenStreetMap nyata untuk fasilitas (P10, P11)

- **Penarikan:** 12 Des 2026 lewat mirror Overpass `overpass.openstreetmap.fr` (server utama dan dua mirror lain saat itu
  gagal). Satu query kotak koordinat (lat -7,85 sampai -6,85; lon 107,2 sampai 108,5): 519 fasilitas, yaitu 323
  puskesmas/klinik, 147 rumah sakit, dan 49 kantor pemerintahan setempat. Lisensi ODbL; berkas mentah disimpan terpisah di
  `data/osm/` dan tidak ikut git.
- **Cakupan adalah kotak koordinat, bukan batas Kabupaten Garut.** Kotak itu juga memuat Kota Bandung dan sekitarnya, jadi
  jumlah di atas **tidak boleh** disebut "fasilitas di Garut". Lembar Desa memakai radius di sekitar satu titik, sehingga
  tidak terpengaruh, tetapi setiap hitungan per wilayah administratif akan keliru.
- **Derau tag OSM:** klasifikasi mengikuti tag mentah. Contoh yang ditemukan: "poskesdes" bertag rumah sakit, "Bidan Pipih"
  bertag rumah sakit. Karena itu jenis fasilitas adalah perkiraan, dan tampilannya wajib berlabel "mungkin tidak lengkap".
  Di sekitar pusat kota Garut (radius 5 km) OSM hanya mencatat 2 puskesmas/klinik, jelas lebih sedikit dari kenyataan.
- **Pencocokan zona:** hanya fasilitas kesehatan, satu panggilan WMS per fasilitas, hasil disimpan dan tidak diulang.
  Uji pada radius 5 km dari pusat kota Garut: 10 fasilitas, 9 berhasil dicocokkan, 1 `tidak_dapat_diperiksa`. Ringkasan
  deskriptif memakai kutipan kelas zona apa adanya (misalnya "6 rumah sakit berada di Zona Kerentanan Gerakan Tanah kelas
  Sangat Rendah (resmi PVMBG)"). Cakupan pencocokan baru sebatas titik uji ini, bukan seluruh 470 fasilitas kesehatan.
- **Bug yang ditemukan dan diperbaiki:** pencocokan zona dengan gerbang API sungguhan sempat gagal `database is locked`
  karena transaksi tertunda bentrok dengan penulisan cache gerbang; sekarang tiap hasil langsung di-commit. Uji lama tidak
  menangkapnya karena memakai fetcher palsu.

## 10. Reproduksi

```bash
python -m gunungapi.evaluate           # parser vs label (memeriksa hash set uji)
python -m gunungapi.evaluate_entitas   # ekstraksi entitas vs label (angka resmi tidak ditimpa)
python -m gunungapi.evaluate_konteks semua  # bentuk+makna jarak + sasaran vs label beku v2
python -m gunungapi.audit_arsip        # parser pada seluruh arsip
python -m pytest tests -q              # 285 uji, tanpa jaringan dan tanpa secret
```

CI (`.github/workflows/tests.yml`) menjalankan semua langkah di atas, kecuali audit arsip yang butuh database, pada setiap push dan pull request. CI juga memeriksa bahwa ketiga set uji tidak berubah sejak dibekukan.
