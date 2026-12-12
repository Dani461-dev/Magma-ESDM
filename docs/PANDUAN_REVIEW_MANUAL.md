# Panduan pekerjaan manual peran B

Lima pekerjaan ini hanya bisa dilakukan manusia. Semua label yang ada sekarang dibuat oleh asisten AI, jadi tanpa pekerjaan
ini klaim akurasi di depan juri tidak punya pemeriksa independen.

| # | Pekerjaan | Siapa | Perkiraan waktu | Hasil dicatat di |
|---|---|---|---|---|
| 1 | Isi kontak BPBD | B | 15–30 menit | `data/kontak_bpbd.json` |
| 2 | Review label gempa (30 kalimat) | B | 30–45 menit | `docs/EVALUATION.md` §4 |
| 3 | Review label entitas rekomendasi (20 teks) | B | 30–40 menit | `docs/EVALUATION.md` §7.1 |
| 4 | Label ganda kategori tindakan (45 butir) | D2 (bukan penulis label) | 45–60 menit | `docs/EVALUATION.md` §9c |
| 5 | Presisi@3 kasus mirip (74 pasang) | dua orang, masing-masing sendiri | 45–60 menit per orang | `docs/EVALUATION.md` §9b |

Urutan yang disarankan kalau waktu terbatas: **1 → 2 → 5 → 4 → 3**. Nomor 1 menentukan apakah Lembar Desa bisa dicetak
lengkap; nomor 2 dan 5 adalah klaim akurasi yang paling mungkin ditanyakan juri.

## Aturan yang berlaku untuk semua pekerjaan

1. **Jangan mengubah label supaya cocok dengan program.** Tujuannya mengukur seberapa sering program salah. Ketidaksepakatan
   yang dicatat jujur lebih berharga daripada angka sempurna.
2. **Jangan membuka keluaran program saat menilai.** Lembar sudah dibuat tanpa keluaran parser; jangan menjalankan parser
   dulu "untuk melihat".
3. **File label beku jangan diedit.** `label_test.tsv`, `entitas_test.tsv`, `konteks_test.tsv`, `konteks_v2_test.tsv`,
   `rekomendasi_baru.jsonl`, `butir_test.tsv`, dan `butir_sampel.json` dijaga hash SHA-256; CI akan gagal kalau isinya berubah. Koreksi ditulis sebagai catatan di
   `docs/EVALUATION.md`, bukan sebagai suntingan file. (`label_dev.tsv` dan `entitas_dev.tsv` boleh dikoreksi, tetapi catat
   baris mana yang diubah.)
4. **Catat angkanya sebagai hitungan**, misalnya "28 dari 30 setuju", bukan persen. Sampelnya kecil.
5. Kalau ragu pada satu baris, pilih "tidak" atau tulis catatan; jangan menebak "ya".

---

## 1. Mengisi kontak BPBD

**Tujuan:** Lembar Desa mencetak nomor BPBD kabupaten. Sekarang nilainya `null`, sehingga lembar menulis "belum diisi".

**Langkah**
1. Cari situs **resmi** pemerintah kabupaten (domain berakhiran `.go.id`) dan halaman BPBD-nya. Mulai dari situs pemkab
   Garut, lalu Lumajang. Cara aman: cari nama kabupaten + "BPBD" di mesin pencari, lalu pastikan alamatnya `.go.id`.
2. Cari nomor yang **dipublikasikan sendiri oleh situs itu** (halaman "Kontak", "Profil", atau kaki halaman). Prioritaskan nomor
   layanan darurat atau Pusdalops kalau ada; kalau tidak ada, nomor kantor BPBD.
3. Buka `data/kontak_bpbd.json` dan isi tiga kolom untuk kabupaten itu:
   ```json
   "garut": {
     "nama": "BPBD Kabupaten Garut",
     "telepon": "(isi persis seperti tertulis di situs)",
     "sumber_url": "https://alamat-halaman-yang-memuat-nomor",
     "diambil": "2026-12-12"
   }
   ```
   - `telepon`: salin persis, termasuk kode area. Dua nomor dipisah " / ".
   - `sumber_url`: alamat **halaman** yang memuat nomor, bukan beranda.
   - `diambil`: tanggal Anda membaca situs itu (format tahun-bulan-tanggal).
4. Periksa:
   ```bash
   python -c "from lensa.lembar import kontak_bpbd; print(kontak_bpbd('garut'))"
   ```
   Hasil yang benar berstatus `ada` dan memuat nomor serta tautan.
5. Simpan ke git dengan paksa, karena folder `data/` di-ignore:
   ```bash
   git add -f data/kontak_bpbd.json
   ```

**Yang tidak boleh:** mengambil nomor dari Google Maps, direktori pihak ketiga, media sosial, atau ingatan. Nomor yang salah
di lembar cetak lebih berbahaya daripada tulisan "belum diisi". Kalau situs resmi tidak memuat nomor, **biarkan `null`**.
Nomor di lembar cetak sebaiknya dicek ulang sebelum dicetak, karena situs bisa berubah.

---

## 2. Review label gempa (30 kalimat)

**Latar:** 150 kalimat laporan aktivitas dilabeli AI (`label_dev.tsv` 50, `label_test.tsv` 100). Penulis parser dan pelabel
berasal dari sistem yang sama, sehingga kesalahan bisa berkorelasi. Anda menjadi pemeriksa independen untuk 30 di antaranya.

**Langkah**
1. Buat lembar:
   ```bash
   python scripts/review_manual.py gempa 30
   ```
   Hasilnya `data/labels/review_gempa.csv`. Supaya enak dibaca, ubah ke Excel:
   ```bash
   python scripts/review_manual.py excel gempa
   ```
   Isi `data/labels/review_gempa.xlsx` (kolom `setuju` berupa pilihan ya/tidak). Perintah `hitung` di bawah otomatis membaca
   file `.xlsx` bila ada.
2. Untuk **setiap baris**: baca kolom `teks` (kalimat asli dari MAGMA) dulu, baru baca kolom `label`. Isi `setuju` dengan `ya`
   atau `tidak`.
3. Cara membaca kalimat:
   - **jenis**: nama gempa sebagaimana tertulis (misalnya "Letusan/Erupsi", "Hybrid/Fase Banyak").
   - **jumlah**: angka sebelum "kali".
   - **amplitudo**: "5.0-40.0 mm" berarti min 5,0 dan maks 40,0; satu angka berarti min = maks. "dominan" dicatat terpisah.
   - **S-P**: "tidak teramati" berarti `tidak disebut`.
   - **durasi**: angka pada "lama gempa".
   - **NIHIL**: hanya bila kalimat menyatakan tidak ada gempa.
4. Kalau `setuju` = `tidak`, tulis nilai yang menurut Anda benar di `label_benar` dan alasannya di `catatan`.
5. Hitung:
   ```bash
   python scripts/review_manual.py hitung gempa
   ```
   Perintah ini menolak berjalan kalau masih ada baris kosong, dan mencetak daftar ketidaksepakatan.
6. **Catat** di `docs/EVALUATION.md` bagian 4 butir 3, misalnya: "Ditinjau 30 label acak oleh <nama>: 29 setuju, 1 tidak (K0xx:
   …)". Kalau ada yang tidak setuju, kirim daftarnya supaya parser dan label dicek ulang.

**Wajar:** 0–2 ketidaksepakatan dari 30. Lebih dari itu berarti ada pola kesalahan, dan itu temuan yang berguna.

---

## 3. Review label entitas rekomendasi (20 teks)

**Latar:** `entitas_dev.tsv` dan `entitas_test.tsv` (32 teks) berisi jarak, arah, dan sungai yang seharusnya terbaca dari teks
rekomendasi.

**Langkah**
1. `python scripts/review_manual.py entitas 20` → `data/labels/review_entitas.csv`.
2. Per baris, baca `teks` lalu kolom `label` (`jarak = … | arah = … | sungai = …`). Cek tiga hal:
   - **Lengkap:** adakah jarak (km/meter), arah mata angin, atau nama sungai di teks yang tidak ada di label?
   - **Tidak berlebih:** adakah isi label yang tidak ada di teks?
   - **Benar:** nilainya sama dengan teks? (misalnya "13 km" bukan "3 km").
3. Isi `setuju` (`ya`/`tidak`), dan untuk `tidak` tulis di `label_benar` apa yang kurang atau salah.
4. `python scripts/review_manual.py hitung entitas`, lalu catat di `docs/EVALUATION.md` bagian 7.1.

**Dua label konteks yang masih diperdebatkan** (opsional, 10 menit): jalankan `python scripts/periksa_manual.py konteks` dan
putuskan (a) "radius 1 km dari pulau baru di sektor barat laut dan tenggara" (N12, Anak Krakatau) itu `radius` atau
`sektoral`, dan (b) "bukaan kawah sejauh 5 km dari puncak" (R08 butir 4) itu `sektoral` atau `radius`. Tulis keputusan
beserta alasan di `docs/EVALUATION.md` §7.2. Kolom sektor, sungai, dan batas belum punya label sama sekali; kalau ada waktu,
itu pekerjaan review berikutnya.

---

## 4. Label ganda kategori tindakan (untuk kappa)

**Latar:** 45 butir rekomendasi Garut diberi kategori oleh AI. Kappa Cohen mengukur seberapa sering dua pelabel sepakat.
Pelabel kedua **tidak boleh melihat label AI** (lembar `butir_lembar_ganda.csv` sudah tanpa label).

**Langkah**
1. Buka `data/labels/butir_lembar_ganda.xlsx` (dibuat dengan `python -m gerakantanah.evaluate_butir excel`). Sheet
   **Petunjuk** memuat definisi tiap kategori, sheet **Penilaian** memuat 45 butir.
2. Untuk setiap baris, tandai `x` pada **semua kolom kategori yang berlaku** (boleh lebih dari satu). Kalau bukan tindakan,
   tandai `x` hanya pada kolom `bukan_tindakan`. Setiap baris wajib punya minimal satu tanda.
3. Simpan dan tutup Excel, lalu jalankan `python -m gerakantanah.evaluate_butir kappa` dan catat hasilnya di
   `docs/EVALUATION.md` §9c. Perintah ini menolak jalan kalau masih ada baris yang belum ditandai, atau kalau
   `bukan_tindakan` dipilih bersama kategori lain.

(Versi CSV `butir_lembar_ganda.csv` tetap bisa dipakai kalau tidak ada Excel; kolom `kategori` diisi `a|b`, atau `-`. Bila
berkas `.xlsx` ada, itu yang dibaca.)

**Kategori dan aturan keputusan** (satu butir boleh banyak kategori):

| Nama | Isi butir yang masuk |
|---|---|
| `relokasi` | memindahkan atau mengungsikan warga/rumah, titik pengungsian. Bukan sekadar kata "lahan relokasi". |
| `larangan_membangun` | melarang atau membatasi membangun dan beraktivitas: tidak mengembangkan permukiman, jarak aman/sepadan, batas jumlah bangunan, jenis bangunan, larangan memotong lereng atau membuat kolam/lahan basah. |
| `drainase_air` | mengatur atau mengendalikan air: drainase, saluran kedap, kolam, normalisasi sungai atau alur, air tanah. |
| `perkuatan_lereng` | pekerjaan fisik pada lereng: tembok atau talud penahan, terasering/berjenjang, pelandaian, pemadatan, menutup retakan. |
| `vegetasi` | menanam atau mempertahankan tumbuhan, mengubah tata guna lahan. |
| `pemantauan_hujan` | meningkatkan kewaspadaan saat hujan, memantau retakan atau perkembangan, melapor. |
| `sosialisasi_rambu` | sosialisasi, rambu, penyuluhan, mengikuti arahan BPBD atau pemda, peringatan dini. |
| `kajian_lanjutan` | penyelidikan atau kajian lanjutan, pemetaan detail, uji geoteknik. |
| `penanganan_darurat` | evakuasi korban, pembersihan material longsoran, perbaikan rumah, jalan, atau jembatan, infrastruktur. |
| `kelayakan_lahan` | butir yang menilai layak atau tidaknya lahan relokasi: kondisi lahan, syarat, luas yang direkomendasikan. |
| `-` | bukan tindakan: judul, keterangan gambar, pengamatan, pernyataan wewenang PVMBG, pengantar. |

Aturan ini ditulis dari kebiasaan pelabelan AI, jadi sebagian batasnya memang subjektif (misalnya apakah menutup retakan masuk
perkuatan lereng atau drainase). **Isi menurut penilaian Anda sendiri**; selisih itulah yang diukur kappa.

**Membaca hasil:** kappa di atas 0,8 sangat baik, 0,6–0,8 baik, 0,4–0,6 sedang, di bawah 0,4 rendah. Laporkan angkanya apa
adanya. Kalau rendah, tulis itu di dokumen evaluasi dan jelaskan bahwa kategori adalah perkiraan; jangan mengubah label agar
kappa naik.

---

## 5. Presisi@3 kasus mirip

**Latar:** untuk 15 kajian, program mengusulkan tiga kajian "mirip" dari kabupaten lain, dengan dua metode (BM25 dan e5).
Dua orang menilai tiap pasangan; metode disembunyikan dari penilai.

**Yang harus ada:** dua penilai, masing-masing mengerjakan sendiri tanpa berdiskusi.

**Langkah**
1. Buat dua berkas dengan `python -m gerakantanah.kasus_mirip_eval excel`: `data/labels/kasus_mirip_penilai1.xlsx` untuk
   penilai 1 dan `kasus_mirip_penilai2.xlsx` untuk penilai 2. Isinya sama; tiap penilai hanya memegang berkasnya sendiri.
   **Jangan menambah, menghapus, atau mengurutkan ulang baris.** Baris dengan warna sama adalah satu kueri.
2. Setiap penilai mengisi kolom `nilai` (kuning, kolom paling kanan) dengan `1` atau `0` untuk setiap baris (ada dropdown).
3. Kriteria (ditulis sebelum melihat hasil; tertulis juga di sheet Petunjuk): beri **1** bila kandidat adalah jenis gerakan
   tanah yang sama (longsor, aliran bahan rombakan, rayapan, amblesan, dan seterusnya) dengan pemicu atau kondisi yang
   sebanding, sehingga rekomendasi PVMBG-nya layak dibaca untuk kajian kueri. Beri **0** bila jenisnya berbeda atau kondisinya
   jelas berbeda. Bandingkan kolom `kueri_kejadian` dengan `kandidat_kejadian`.
4. Kumpulkan kedua berkas (simpan dan tutup Excel dulu), lalu gabungkan dan hitung:
   ```bash
   python -m gerakantanah.kasus_mirip_eval gabung data/labels/kasus_mirip_penilai1.xlsx data/labels/kasus_mirip_penilai2.xlsx
   python -m gerakantanah.kasus_mirip_eval hitung
   ```
   Perintah `gabung` menolak berkas yang nilainya bukan 0/1 atau masih ada yang kosong. Berkas `.csv` salinan lembar juga
   masih diterima.
5. Catat hasilnya di `docs/EVALUATION.md` §9b, mengganti tulisan "BELUM ADA ANGKA PRESISI".

**Membaca hasil:** `presisi_at_3` per metode dihitung hanya bila **kedua** penilai setuju bahwa kandidat relevan. Perhatikan
selang kepercayaan: dengan 15 kueri selangnya akan lebar. Kalau selang kedua metode saling tumpang tindih, tulis "kedua metode
setara pada 15 kueri" dan jangan mengklaim satu lebih baik. Jangan menampilkan skor kemiripan ke pengguna.

---

## Setelah selesai

- Beri tahu angkanya (setuju/tidak, kappa, presisi@3) supaya `docs/EVALUATION.md`, README, dan halaman Metode & Evaluasi
  diperbarui dengan angka yang sama.
- Lembar hasil (`review_*.xlsx`, `kasus_mirip_penilai*.xlsx`, `butir_lembar_ganda.xlsx`, dan `kasus_mirip_lembar.csv` hasil
  gabungan) boleh disimpan di repo dengan `git add -f data/labels/<nama>`; kalau tidak, kirim lewat chat tim.
- Jangan menyunting `data/labels/kasus_mirip_kunci.json`: berkas itu menyimpan metode tiap kandidat dan membuka penilaian buta.
