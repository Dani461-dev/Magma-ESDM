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

### 7.2 Konteks jarak dan sasaran (`ekstraksi_rekomendasi.py`, tabel `rekomendasi_field`)

Setiap angka jarak diberi **konteks**, karena "13 km" dan "radius 5 km" punya arti berbeda bagi warga:

| Konteks | Arti | Contoh (Semeru, versi terkini) |
|---|---|---|
| `radius` | Lingkaran di sekitar puncak/kawah | "radius 5 Km dari kawah/puncak" |
| `sektoral` | Jarak ke arah sektor tertentu | "sektor tenggara … sejauh 13 km" |
| `sempadan_sungai` | Jarak dari tepi sungai | "500 meter dari tepi sungai" |
| `jangkauan_bahaya` | Jangkauan potensi bahaya | "hingga jarak 17 km dari puncak" |

**Sasaran** adalah pihak yang disapa rekomendasi, dicocokkan dengan kamus tetap (masyarakat, penduduk, pengunjung, wisatawan, pendaki, pedagang, pengelola wisata, pelaku wisata, pemerintah daerah, BPBD).

**Gagal-tertutup per butir:** kalau tidak ada kata kunci yang menentukan konteks, butir ditandai `yakin = 0` dan tidak boleh ditampilkan sebagai angka terstruktur. Kalimat asli tetap tampil.

**Protokol:** label untuk 32 teks yang sama dengan §7.1 ditulis **sebelum ekstraktor ada**. Label set uji (Sinabung, Ili Lewotolok, Merapi) dibekukan dengan SHA-256 `4eb3028b…62b2b743` (`FROZEN_KONTEKS_TEST.sha256`). Ekstraktor disetel hanya pada set pengembangan (Semeru, Guntur, Papandayan).

**Hasil (dijalankan sekali pada set uji; angka resmi):**

| Set | Butir jarak | Benar | Abstain (disembunyikan) | **Salah diam** | Sasaran presisi / recall |
|---|---|---|---|---|---|
| Pengembangan | 38 | 38 | 0 | 0 | 37/37 · 37/37 |
| **Uji akhir** | 46 | **36 (78%; CI 95% 64–88%)** | 5 | **5 (11%; CI 5–23%)** | 58/58 · 58/58 |

**Kesalahan uji:** semuanya ada di Merapi (R08, R11, R12). Kalimat seperti "Potensi bahaya saat ini berupa guguran lava dan awanpanas **pada sektor** tenggara … sejauh maksimal 3 km" terbaca `sektoral`, padahal label `jangkauan_bahaya`. Pola ini tidak ada di set pengembangan. Kelima salah diam adalah tertukarnya sektoral dengan jangkauan bahaya. Nilai km-nya sendiri selalu benar.

**Perbaikan pasca-uji:** butir bernomor yang dibuka dengan "Potensi bahaya" diberi konteks `jangkauan_bahaya`. Setelah perbaikan, set uji menjadi 46/46, tetapi angka itu **tidak** dihitung sebagai akurasi karena aturannya dibuat setelah melihat set uji. Angka resmi tetap 36/46, dan `evaluate_konteks.py` tidak menimpanya.

**Batasan:** n kecil (32 teks dari 6 gunung). Pelabel dan penulis ekstraktor sama (Claude). Batas antara `sektoral` dan `jangkauan_bahaya` memang bisa diperdebatkan, sehingga label perlu ditinjau anggota B. Untuk gunung baru, tampilkan konteks hanya setelah teksnya diperiksa manusia.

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

## 10. Reproduksi

```bash
python -m gunungapi.evaluate           # parser vs label (memeriksa hash set uji)
python -m gunungapi.evaluate_entitas   # ekstraksi entitas vs label (angka resmi tidak ditimpa)
python -m gunungapi.evaluate_konteks semua  # konteks jarak + sasaran vs label beku
python -m gunungapi.audit_arsip        # parser pada seluruh arsip
python -m pytest tests -q              # 285 uji, tanpa jaringan dan tanpa secret
```

CI (`.github/workflows/tests.yml`) menjalankan semua langkah di atas, kecuali audit arsip yang butuh database, pada setiap push dan pull request. CI juga memeriksa bahwa ketiga set uji tidak berubah sejak dibekukan.
