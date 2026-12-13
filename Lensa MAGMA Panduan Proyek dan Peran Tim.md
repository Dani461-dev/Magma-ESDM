# Lensa MAGMA — Panduan Proyek dan Peran Tim

**Versi 3.5 · 11 Desember 2026, 22.15 WIB · MAGMA API Hackathon 2026 (PVMBG – Badan Geologi)**

> **Baru di versi 3.5:** "Lihat untuk lokasi saya sekarang" (GPS sekali, tidak disimpan), "Ikuti tempat" (hingga 5 tempat) + Web Push yang hanya terkirim setelah persetujuan BPBD, tombol "Bagikan ke WhatsApp", dan QR di lembar cetak untuk pendatang. Pengiriman ke nomor HP dan pelacakan lokasi terus-menerus dicoret.

> **Versi 3.4:** layer fasilitas penting (OpenStreetMap) + fasilitas di sekitar titik dengan zona resminya, Daftar Fasilitas untuk BPBD (cetak/CSV), titik kumpul tercatat (kalau sempat), dan Mode Admin BPBD tanpa siaran massal (kalau sempat). Rute evakuasi dan pengumuman langsung ke fasilitas dicoret.

> **Versi 3.3:** susunan tim menjadi **1 backend (A), 1 data science (B, memegang semua pekerjaan data gunung api + gerakan tanah), 2 frontend/UI-UX (D1 Frontend Engineer, D2 UI/UX Designer & Riset)**. Frontend memakai API JSON dari backend; jadwal dan kontrak API disesuaikan.

> **Baru di versi 3.2:** Lembar Desa (jembatan ke warga) dan rantai dampak ke ketangguhan masyarakat yang ditulis eksplisit (bagian 2A).

> **Baru di versi 3.1 (dari tanya jawab panitia):** layer peta resmi PVMBG lewat WMS publik (`ga_rek`, `zkgt_indonesia`, `prakiraan_{tahun}_{bulan}`, `KRB_GA_2023_KSP`), fitur "Cek titik terhadap zona rekomendasi resmi", kelas zona resmi saat klik peta Garut, pencarian desa dengan kode wilayah Kemendagri, kewajiban git, batas 13 Des 23.59 WIB, dan pentingnya deploy.

> Dokumen ini menggantikan semua versi sebelumnya. Isinya dua bagian:
> - **Bagian I — Penjelasan proyek:** apa yang kita bangun dan kenapa.
> - **Bagian II — Peran tim:** apa yang dikerjakan setiap orang, kapan, dan kapan dianggap selesai.

> **Pitch 30 detik:** "Rekomendasi PVMBG sering tidak sampai ke dalam keputusan dan aturan. Di Marapi 2023, larangan 3 km tidak masuk SOP pendakian. Di banyak kabupaten, pemda menunggu atau kehilangan jejak kajian PVMBG sebelum memutuskan relokasi. Lensa MAGMA mengubah rekomendasi PVMBG dari teks panjang menjadi data yang bisa dilacak, dibandingkan, dan dipakai sistem lain. Lensa menunjukkan apa yang berubah dari rekomendasi gunung api dan kapan, lalu menyiapkan lembar perubahan untuk pemegang SOP. Untuk BPBD, satu klik di peta menampilkan semua kajian PVMBG di sekitar desa dan kasus serupa di tempat lain. Semua dikutip apa adanya, dengan sumber dan waktu terbit. Lensa bukan kanal peringatan; Lensa membuat rekomendasi resmi bisa dipakai."

---

# BAGIAN I — PENJELASAN PROYEK

## 1. Ide utama dalam satu kalimat

**"Rekomendasi sebagai data."** Lensa MAGMA mengubah rekomendasi resmi PVMBG yang berbentuk teks menjadi data terstruktur yang bisa **dilacak perubahannya**, **dicari berdasarkan lokasi**, dan **dibaca sistem lain**, tanpa mengubah isi resminya.

## 2. Masalah → fitur (setiap bukti punya jawabannya)

| Bukti masalah | Apa yang terjadi | Fitur Lensa yang menjawab |
|---|---|---|
| **Marapi 2023** | Larangan 3 km dari PVMBG tidak masuk SOP pendakian. 23 pendaki meninggal | **Jejak Rekomendasi** + **Lembar Perubahan** untuk pemegang SOP + **feed data** yang bisa dibaca sistem booking |
| **Raung 2015** | Rekomendasi PVMBG 3 km, rencana daerah memakai 20 km | **Jejak Rekomendasi**: angka resmi terkini dan riwayatnya selalu terlihat jelas |
| **Garut 2020, Cianjur 2025, Bandung Barat 2026** | Pemda menunggu atau kehilangan jejak kajian PVMBG sebelum memutuskan relokasi | **Peta Kajian Sekitar**: klik satu titik, lihat semua kajian PVMBG di sekitarnya + kasus mirip |

**Apa bedanya dengan MAGMA?**
- MAGMA menampilkan **rekomendasi terbaru** di setiap laporan dan **riwayat level** status. MAGMA **tidak** menampilkan riwayat perubahan rekomendasi.
- MAGMA menampilkan **daftar** kajian gerakan tanah berdasarkan tanggal. MAGMA **tidak** menyediakan pencarian kajian berdasarkan lokasi atau kemiripan kasus.
- MAGMA menerbitkan rekomendasi sebagai **teks**. Lensa menambahkan **field terstruktur** (jarak, sektor, sungai, sasaran) dan **feed perubahan** untuk sistem lain.
- Peta resmi PVMBG (zona rekomendasi, ZKGT, prakiraan gerakan tanah) tersedia sebagai layer terpisah. Lensa **menyatukannya dengan teks rekomendasi dan kajian** di satu tempat, sehingga satu titik bisa dicek terhadap semua informasi resmi sekaligus.

## 2A. Rantai dampak ke ketangguhan masyarakat

Kriteria terbesar lomba (25%) adalah **dampak terhadap ketangguhan masyarakat**. Lensa tidak membuat aplikasi warga ke-20. Lensa memperkuat **keputusan yang melindungi warga**.

```
Rekomendasi & zona resmi PVMBG
        │  (teks panjang, tersebar, mudah terlupa)
        ▼
Lensa MAGMA: jejak perubahan · zona resmi di satu titik · kajian sekitar · kasus mirip
        │
        ├──► BPBD / pemda ───────────► keputusan relokasi ke lahan yang sudah dikaji
        ├──► pengelola pendakian/wisata ─► SOP memuat larangan PVMBG terbaru
        └──► perangkat desa / Destana ──► Lembar Desa dibacakan & ditempel di desa
                                              │
                                              ▼
                     Warga calon relokasi, pendaki & wisatawan, warga bantaran sungai
                     terlindungi oleh keputusan dan aturan yang memakai rekomendasi resmi
```

| Mata rantai | Bukti kegagalan nyata | Fitur Lensa |
|---|---|---|
| Rekomendasi → SOP pengelola | Marapi 2023: larangan 3 km tidak masuk SOP pendakian | Jejak Rekomendasi, Cek titik, Lembar Perubahan, feed |
| Rekomendasi → rencana daerah | Raung 2015: rekomendasi 3 km, rencana daerah 20 km | Jejak Rekomendasi (angka resmi terkini + riwayatnya) |
| Kajian → keputusan relokasi | Garut 2020, Cianjur 2025, Bandung Barat 2026: pemda menunggu atau kehilangan jejak kajian | Peta Kajian Sekitar, tanda kajian lahan relokasi, kasus mirip |
| Keputusan → warga | Warga lebih percaya perangkat desa dan tokoh lokal | **Lembar Desa** untuk perangkat desa dan relawan Destana |

**Dimensi ketangguhan yang disentuh** (mengikuti Kerangka Sendai): memahami risiko, **tata kelola risiko** (paling kuat), kesiapsiagaan, dan **pemulihan "membangun kembali lebih baik"** lewat kajian lahan relokasi.

**Kalimat untuk pitch dan README:** "Ketangguhan masyarakat tidak hanya soal warga tahu status gunung, tapi juga soal keputusan yang melindungi mereka: SOP wisata yang memuat larangan PVMBG, dan relokasi ke lahan yang sudah dikaji. Lensa memastikan rekomendasi resmi benar-benar dipakai dalam keputusan itu, lalu sampai ke desa lewat Lembar Desa."

## 3. Dua momen "aha"

### Aha 1 — "Apa yang berubah?": Jejak Rekomendasi Gunung Api

Untuk gunung api yang dipilih (Semeru sebagai cerita utama, ditambah gunung lain yang berstatus Level II ke atas saat data ditarik, dan Marapi jika datanya tersedia):

1. **Riwayat versi.** Setiap kali teks rekomendasi di laporan PVMBG berubah, Lensa menyimpannya sebagai versi baru beserta tanggal dan nomor laporan.
2. **Sorotan perubahan.** Versi lama dan baru ditampilkan berdampingan. Bagian yang berubah disorot, misalnya jarak km, arah sektor, nama sungai, atau siapa yang dilarang.
3. **Field terstruktur.** Dari teks, Lensa mengekstrak:
   - `jarak_km` (misalnya radius dan jarak sektoral),
   - `sektor` (arah: tenggara, barat daya, dst.),
   - `sungai` (misalnya Besuk Kobokan),
   - `sasaran` (masyarakat, wisatawan, pendaki).

   Teks asli **selalu** tampil di sampingnya. Field yang tidak yakin terbaca **tidak ditampilkan**.
4. **Lembar Perubahan.** Satu halaman yang bisa dicetak atau diunduh untuk pemegang SOP (BPBD, pengelola pendakian, dinas pariwisata). Berisi versi lama vs baru, tanggal terbit, **tanggal cetak yang mencolok**, **kode QR ke versi terkini**, dan kalimat **"Cek MAGMA untuk status dan rekomendasi terkini."**
5. **Feed perubahan rekomendasi.** Endpoint terbuka milik Lensa:
   - `/api/rekomendasi/{kode_gunung}/terkini.json` — versi terkini: teks asli + field terstruktur + sumber + waktu terbit + disclaimer.
   - `/feed/perubahan-rekomendasi.atom` — catatan perubahan untuk dibaca sistem lain.

   Feed adalah **catatan perubahan dokumen yang ditarik oleh sistem lain**, bukan notifikasi yang dikirim ke HP.
6. **Peta zona rekomendasi resmi.** Layer `pmbgi:ga_rek` (Peta Zona Rekomendasi Gunungapi) dan `pmbgi:KRB_GA_2023_KSP` (KRB gunung api) ditampilkan di samping teks rekomendasi, lengkap dengan legenda resmi (GetLegendGraphic), sumber, dan waktu pembaruan.
7. **Cek titik terhadap zona rekomendasi resmi.** Pengelola pendakian atau BPBD memasukkan koordinat (misalnya basecamp, pos jalur, atau lokasi kegiatan). Lensa memanggil GetFeatureInfo pada `ga_rek` dan menampilkan **atribut zona resmi apa adanya**, berdampingan dengan teks rekomendasi terbaru. Contoh pertanyaan yang dijawab: "Apakah titik dalam SOP kami berada di dalam zona rekomendasi PVMBG?" Ini jawaban paling langsung untuk kasus Marapi.

   Lensa **tidak** menyimpulkan "aman" atau "tidak aman". Lensa hanya mengutip atribut zona dan teks rekomendasi.

### Aha 2 — "Sebelum memutuskan relokasi": Peta Kajian Sekitar (Garut)

1. Staf BPBD **klik satu titik** di peta Garut, atau mengetik nama desa/kecamatan (memakai kode wilayah Kemendagri sampai tingkat desa).
2. Dalam hitungan detik muncul:
   - **kelas zona resmi di titik itu**, dari GetFeatureInfo dan dikutip apa adanya:
     - Zona Kerentanan Gerakan Tanah (`pmbgi:zkgt_indonesia`);
     - Prakiraan wilayah potensi gerakan tanah bulan ini (`pmbgi:prakiraan_2026_12`). Ini **produk prakiraan resmi PVMBG**, bukan buatan Lensa;
   - **semua kajian PVMBG dalam radius tertentu** dari titik itu (misalnya 5 atau 10 km, dihitung dari koordinat kajian), urut dari yang terdekat;
   - **kajian kelayakan lahan relokasi** yang pernah diperiksa, ditandai khusus;
   - **rekomendasi asli** setiap kajian dan tautan ke MAGMA;
   - **tiga kasus mirip** dari kabupaten lain beserta rekomendasi PVMBG di sana;
   - **fasilitas penting di sekitar titik** (rumah sakit, puskesmas, sekolah, kantor desa) dari OpenStreetMap, masing-masing dengan **kelas zona resmi** di lokasinya, dikutip apa adanya. Label: "Data fasilitas dari OpenStreetMap, mungkin tidak lengkap."
3. Ringkasan **jenis tindakan yang paling sering diminta PVMBG di Garut**, ditulis sebagai hitungan ("drainase: x dari N kajian").
4. Label kosong yang jujur: "Belum ada kajian PVMBG di sekitar titik ini. Kajian dibuat atas permintaan daerah, jadi ketiadaan kajian tidak berarti tidak ada bahaya."
5. **Lembar Desa** (jembatan ke warga). Dari titik atau desa yang dipilih, Lensa membuat satu halaman A4 berbahasa sederhana untuk perangkat desa dan relawan Destana, untuk ditempel di balai desa, dibacakan di musyawarah, atau dibawa ke rapat warga soal relokasi. Isinya:
   - nama desa/titik dan peta kecil lokasinya;
   - **kelas zona resmi** di titik itu (ZKGT, prakiraan gerakan tanah bulan ini, dan zona rekomendasi gunung api bila relevan), dikutip apa adanya dengan legenda resmi;
   - **kutipan rekomendasi PVMBG** yang berlaku (gunung api terdekat dan/atau kajian gerakan tanah terdekat);
   - daftar kajian PVMBG di sekitar desa beserta tanggalnya;
   - daftar fasilitas penting di sekitar desa beserta kelas zona resminya (data OpenStreetMap, berlabel mungkin tidak lengkap);
   - **tanggal cetak yang mencolok**, **QR ke versi terkini**, "Sumber: MAGMA Indonesia, PVMBG", "Cek MAGMA untuk informasi terkini", dan "Lembar ini bukan peringatan resmi PVMBG";
   - kontak BPBD setempat (teks statis dari situs resmi kabupaten).

   Lembar Desa **tidak** berisi kesimpulan "aman/tidak aman" atau saran tindakan buatan Lensa.
6. **Daftar Fasilitas untuk BPBD.** Dari titik atau desa yang dipilih, Lensa menyiapkan daftar fasilitas penting di sekitarnya beserta kelas zona resminya, bisa dicetak atau diunduh (CSV). **BPBD yang memutuskan dan menghubungi fasilitas itu lewat jalur resmi mereka.** Lensa tidak mengirim pengumuman ke fasilitas.
7. **Titik kumpul tercatat** (kalau sempat). Titik kumpul/tempat evakuasi yang tercatat di OpenStreetMap ditampilkan dengan label: "Titik kumpul tercatat di OpenStreetMap, belum tentu ditetapkan BPBD. Ikuti arahan BPBD dan petugas setempat." Tanpa rute dan tanpa kata "aman".

### Pelengkap — Mode Admin BPBD (kalau sempat)

Untuk menjaga konfirmasi resmi, Lensa bisa punya **satu halaman admin untuk petugas BPBD**:
- Petugas BPBD **meninjau dan menyetujui** Lembar Desa atau Daftar Fasilitas sebelum dicetak/dibagikan. Lembar yang disetujui mendapat tanda **"Ditinjau BPBD [nama kabupaten], [tanggal]"**.
- Petugas BPBD bisa menambahkan **"Catatan BPBD"** (misalnya titik kumpul yang ditetapkan BPBD atau nomor posko). Catatan ini tampil **terpisah** dari data PVMBG, dengan label jelas "Catatan BPBD, bukan informasi PVMBG". Data PVMBG tidak pernah bisa diubah lewat admin.
- Penyebaran tetap lewat **kanal BPBD sendiri** (grup WhatsApp, surat, musyawarah desa): admin cukup mengunduh lembar atau menyalin tautannya. **Lensa tidak melakukan siaran massal** dan tidak menyimpan data kontak warga.
- Syarat keamanan (aturan 7.1, tidak ada fungsi admin tanpa autentikasi): login admin dengan kata sandi ter-hash, sesi aman, pembatas percobaan login, log audit setiap persetujuan, dan akun demo terpisah untuk juri.
- Di demo, akun admin diperankan sebagai "petugas BPBD (simulasi)".

### Pelengkap — Menjangkau warga secara langsung

Setelah lembar disetujui BPBD, informasinya sampai ke warga lewat tiga jalur, **tanpa menyimpan nomor HP dan tanpa melacak lokasi**:

| Kebutuhan warga | Solusi | Tingkat |
|---|---|---|
| Sedang berada di suatu tempat dan ingin tahu informasi resmi di situ | **"Lihat untuk lokasi saya sekarang"**: GPS dibaca sekali saat tombol ditekan → Lembar Desa untuk titik itu (zona resmi, rekomendasi berlaku, kajian sekitar, fasilitas). Koordinat tidak disimpan dan tidak dikirim lewat URL | **Pembeda** |
| Tempat yang rutin dipedulikan (rumah, kerja, kampung halaman, sekolah anak) | **"Ikuti tempat"**: hingga 5 tempat dengan nama sendiri ("Rumah", "Rumah Ibu"). Web Push **hanya terkirim setelah petugas BPBD menyetujui** Lembar Desa tempat itu. Isi notifikasi: "Lembar Desa [nama] telah ditinjau BPBD [kabupaten], [tanggal]. Buka untuk membaca." Ada riwayat notifikasi di aplikasi dan tombol "Berhenti mengikuti" | Dibangun 13 Des (`/app/ikuti`, Admin BPBD di `/app/bpbd`) |
| Grup warga yang sudah ada (RT, PKK, desa) | **"Bagikan ke WhatsApp"**: tombol yang membuka WhatsApp dengan pesan + tautan lembar yang disetujui. Tidak memakai API berbayar, tidak menyimpan nomor | Kalau sempat (murah) |
| Pendatang, pendaki, wisatawan | **QR di Lembar Desa dan Lembar Perubahan** yang ditempel di basecamp, pos pendakian, atau balai desa | Sudah ada (bagian dari lembar cetak) |

Aturan:
- **Tidak ada notifikasi otomatis dari data PVMBG.** Pemicunya selalu persetujuan petugas BPBD.
- Langganan Web Push hanya menyimpan *endpoint* push browser + daftar tempat yang diikuti, tanpa nama, nomor HP, atau lokasi pengguna.
- Notifikasi di dalam aplikasi (riwayat) menjadi alternatif open source untuk layanan push bawaan browser, sesuai jawaban panitia.

**Status 13 Des: "Ikuti tempat" versi penuh dibangun.** Sebelumnya ditunda karena tiga alasan; ketiganya kini dijawab:
- *Web Push ada di daftar Dicoret.* Dipindah ke "Kalau sempat → dibangun" setelah semua Wajib berjalan. Tanpa kunci VAPID di server, push mati dan riwayat di aplikasi tetap berjalan.
- *Butuh Admin BPBD dengan login.* Dibangun di `/app/bpbd`: akun per pegawai (koordinator dan petugas) dalam satu dashboard per instansi, kata sandi ter-hash scrypt di database, kata sandi sementara yang wajib diganti, batas wilayah per kabupaten, token sesi acak (server hanya menyimpan hash-nya, berakhir 8 jam, dicabut saat keluar), batas 5 percobaan gagal per 15 menit per IP, dan log audit untuk setiap masuk, gagal masuk, keluar, dan persetujuan. Semua endpoint `/api/admin/*` menolak permintaan tanpa sesi.
- *Draf otomatis (ditambahkan 13 Des sore).* Sistem menyusun draf saat rekomendasi atau status PVMBG berubah; petugas menambah Catatan BPBD (titik kumpul yang ditetapkan BPBD, posko) dan menyetujui. Pemicunya tetap persetujuan petugas, bukan data PVMBG. "Tempat aman" tidak pernah disimpulkan Lensa; hanya muncul kalau ditulis petugas di Catatan BPBD. Kepala desa dan rumah sakit menerima kalau mengikuti desanya, atau lewat "Bagikan ke WhatsApp" dari BPBD; nomor HP tidak disimpan.
- *Langganan push menyimpan data pengguna.* Server hanya menyimpan endpoint push browser dan kode desa yang diikuti. Nama tempat buatan warga dan daftar tempat ada di perangkat warga. Endpoint dibatasi ke layanan push browser yang dikenal (mencegah SSRF), dan langganan yang kedaluwarsa (HTTP 404/410) dihapus otomatis.

**Rencana pengembangan (ditulis di README, tidak dibangun):** jika BPBD memiliki kanal SMS atau WhatsApp resmi, Lensa dapat meneruskan lembar yang telah disetujui ke kanal tersebut. Pengiriman langsung ke nomor HP warga tidak dibangun sekarang karena butuh API berbayar, verifikasi nomor (OTP), dan pengelolaan data pribadi sesuai UU PDP.

**Kenapa bukan siaran massal?** Siaran ke semua warga atau fasilitas mengubah Lensa menjadi kanal peringatan, butuh data kontak pribadi dan persetujuannya (UU PDP), menambah risiko pesan palsu, dan membutuhkan waktu yang tidak kita punya. Ini juga arah yang sudah banyak dikerjakan tim lain.

### Pengikat — Usulan skema untuk PVMBG

Field terstruktur dari Aha 1 diusulkan sebagai **skema yang bisa ditambahkan PVMBG ke API-nya sendiri** (`SCHEMA_PROPOSAL.md`), lengkap dengan angka akurasi ekstraksi Lensa. Kalau suatu saat PVMBG menerbitkan field resmi itu, parser Lensa tidak dibutuhkan lagi dan Lensa tinggal membaca field resmi. Ini jawaban untuk pertanyaan "siapa yang merawat setelah kalian lulus".

## 4. Halaman yang dibangun

| Halaman | Isi |
|---|---|
| **Jejak Rekomendasi** (per gunung) | Status resmi (persis MAGMA) · "Yang diminta PVMBG" (verbatim) · garis waktu versi rekomendasi · sorotan perubahan · field terstruktur · peta zona rekomendasi resmi (`ga_rek`) + legenda · **Cek titik** · tombol Lembar Perubahan · tautan feed |
| **Peta Kajian Garut** | Peta + tabel pengganti · layer ZKGT dan prakiraan bulan ini + legenda · klik titik atau cari desa → kelas zona resmi + kajian sekitar · tanda kajian lahan relokasi · kasus mirip · jenis tindakan terbanyak |
| **Lembar Perubahan** (cetak) | Satu halaman A4 untuk pemegang SOP: versi lama vs baru, tanggal cetak, QR, "cek MAGMA" |
| **Daftar Fasilitas untuk BPBD** | Fasilitas penting di sekitar titik/desa + kelas zona resmi; cetak dan unduh CSV |
| **Lokasi saya sekarang** | Tombol GPS sekali → Lembar Desa untuk titik pengguna (koordinat tidak disimpan) |
| **Tempat yang saya ikuti** (kalau sempat) | Hingga 5 tempat, riwayat notifikasi, berhenti mengikuti |
| **Admin BPBD** (kalau sempat) | Login petugas, tinjau & setujui Lembar Desa/Daftar Fasilitas, tambah Catatan BPBD, log audit |
| **Lembar Desa** (cetak) | Satu halaman A4 untuk perangkat desa/Destana: zona resmi, rekomendasi berlaku, kajian sekitar, tanggal cetak, QR |
| **Metode & Evaluasi** | Cara kerja, akurasi ekstraksi, presisi kasus mirip, apa yang sengaja tidak dilakukan |
| **Kesesuaian Status** | Hasil uji otomatis "N/N cocok · diperiksa [waktu]" |
| **Feed & API Lensa** | Dokumentasi singkat endpoint JSON/Atom untuk sistem lain |

Setiap tampilan memuat: **"Sumber: MAGMA Indonesia, PVMBG"**, **waktu terbit**, dan **"Aplikasi ini bukan kanal peringatan resmi PVMBG."**

## 5. Peran data science

| Analisis | Pertanyaan yang dijawab | Metode | Evaluasi |
|---|---|---|---|
| **Deteksi perubahan rekomendasi** | "Apa yang berubah, dan kapan?" | Normalisasi teks → hash per versi → `difflib` untuk sorotan | Semua versi unik diperiksa manual |
| **Ekstraksi informasi** | "Berapa km, sektor mana, sungai apa, untuk siapa?" | Aturan regex + kamus arah dan nama sungai, gagal-tertutup | Presisi & recall per field pada semua versi rekomendasi yang dilabel |
| **Pencarian spasial** | "Kajian apa saja di sekitar desa ini, dan zona resmi apa di titik ini?" | Jarak haversine dari koordinat kajian + GetFeatureInfo layer resmi + gazetir desa (kode wilayah Kemendagri) | Dicek manual pada beberapa titik; atribut zona dibandingkan dengan tampilan peta resmi |
| **Kasus mirip** | "Apa rekomendasi PVMBG untuk kasus serupa di tempat lain?" | Embedding multilingual-e5-small vs BM25 | Presisi@3 pada 15 kueri, dinilai dua orang |
| **Kategori tindakan** | "Tindakan apa yang paling sering diminta di Garut?" | Pecah rekomendasi per butir → kategori berbasis aturan | Presisi & recall pada 100–120 butir berlabel |

**Sengaja tidak dilakukan:** prediksi, skor risiko, statistik pembanding angka gempa, klasterisasi gempa, deteksi anomali, chatbot LLM, meringkas rekomendasi dengan AI, dan **memodelkan ulang data potensi/kerentanan** (KRB, ZKGT, prakiraan, peta potensi). Panitia menegaskan data riwayat kejadian boleh dijadikan bahan model, tetapi data potensi/kerentanan tidak boleh diprediksi ulang.

**Label informasi turunan.** Field terstruktur, kategori, dan kasus mirip diberi label **"Informasi turunan Lensa, bukan informasi resmi PVMBG"**. Panitia mengizinkan informasi turunan selama tidak mengubah informasi dari MAGMA.

## 6. Menjaga akurasi dan mematuhi aturan

1. **Satu sumber kebenaran status.** Semua tampilan mengambil status dari satu fungsi yang membaca MAGMA API. **Tidak ada status atau tanggal yang diketik manual**, termasuk di video dan slide.
2. **Gagal-tertutup.** Kalau data status lebih tua dari 15 menit atau API tidak bisa dihubungi, status disembunyikan dan diganti "Status terkini tidak dapat diverifikasi — lihat MAGMA".
3. **Mode snapshot beku.** Kredensial lomba bisa nonaktif setelah masa pengembangan (ketentuan 2.10). Kalau API tidak bisa diakses saat penjurian, Lensa masuk mode beku dengan banner jelas: **"Data per [tanggal, jam] WIB. Akses API kompetisi telah berakhir. Cek MAGMA untuk informasi terkini."** Data tidak pernah ditampilkan seolah-olah terkini (ketentuan 8.4).
4. **Token tunggal.** Login sekali, token disimpan di server dan dipakai ulang (ketentuan 2.3). CI **tidak login sendiri**: uji di CI memakai data snapshot, dan uji kesesuaian langsung dijalankan oleh server lewat gerbang API yang sama.
5. **Uji kesesuaian otomatis.** Status yang tampil dibandingkan dengan data API secara berkala. Hasilnya tampil di halaman "N/N cocok".
6. **Pemeriksa kata terlarang** untuk teks buatan Lensa: "prediksi", "aman", "berbahaya", "meningkat", nama level resmi di luar kolom status, dan sejenisnya. Kutipan asli PVMBG dikecualikan.
7. **Keamanan:** secret key hanya di server (`.env`), `.env.example`, teks MAGMA selalu di-escape, validasi input, HTTPS, `pip-audit`, SBOM, tidak ada rahasia di riwayat git, tanpa logo PVMBG/Badan Geologi/ESDM.
8. **Ketergantungan runtime:** model embedding dimasukkan ke image Docker (tidak diunduh saat demo). Peta selalu punya tabel pengganti kalau layanan peta tidak bisa diakses. Keduanya dicantumkan di daftar komponen.
9. **Aturan layer WMS resmi** (dari panitia):
   - Endpoint publik, tanpa token: `https://vsi.esdm.go.id/data/api/public/geohazard/map-layer/wms`. Layanan aktif: GetMap, GetFeatureInfo, GetLegendGraphic. GetCapabilities ditolak.
   - Nama layer wajib lengkap dengan workspace, misalnya `pmbgi:zkgt_indonesia`.
   - **Wajib cache, dilarang menarik tile secara massal.** Pola yang disetujui panitia: sekitar 25 tile per layer di zoom 12, sekali sehari, untuk satu wilayah. Penarikan berlebihan bisa membuat IP diblokir CSIRT ESDM.
   - Tile dan hasil GetFeatureInfo yang disimpan wajib menampilkan "MAGMA Indonesia, PVMBG" + waktu pembaruan, dan tidak tampil sebagai data terkini kalau sudah kedaluwarsa.
   - Atribut zona selalu dikutip apa adanya. Tidak ada kesimpulan "aman/tidak aman".
10. **Git wajib.** Folder `.git` ikut dikumpulkan dan riwayatnya dibaca panitia (commit sah mulai 6 Desember). Commit kecil dan sering, dengan pesan jelas per peran. `.gitignore` dan gitleaks dipasang **sejak commit pertama**, karena rahasia yang pernah ter-commit akan tetap terbaca di riwayat.

## 7. Data dan API

**MAGMA tetap sumber utama.** Panitia mengizinkan API lain asalkan MAGMA tetap komponen utama.

| Sumber | Keputusan | Untuk apa |
|---|---|---|
| MAGMA API: status, laporan aktivitas (`var/filter` untuk riwayat rekomendasi), gerakan tanah, wilayah | **Pakai, utama** | Semua fitur |
| **MAGMA WMS publik** (workspace `pmbgi`): `ga_rek`, `KRB_GA_2023_KSP`, `zkgt_indonesia`, `prakiraan_{tahun}_{bulan}` | **Pakai** | Peta zona resmi, Cek titik (GetFeatureInfo), legenda resmi. Ditampilkan apa adanya, di-cache harian |
| MAGMA endpoint publik lain yang terdokumentasi: CAP VEN (poligon), cek lokasi | Pakai seperlunya | Pembanding field jarak dari teks; konteks lokasi |
| Kode wilayah Kemendagri (tingkat desa) | Pakai (cek lisensi dataset) | Pencarian desa di Peta Garut. Endpoint wilayah MAGMA hanya sampai kecamatan; panitia mengizinkan data ini |
| OpenStreetMap (fasilitas: `amenity=hospital/clinic/school/townhall`, `healthcare=*`; titik kumpul: `emergency=assembly_point`) | Pakai, ditarik **sekali** untuk Garut & Lumajang lalu disimpan lokal | Layer fasilitas penting, Daftar Fasilitas, titik kumpul tercatat. Atribusi "© OpenStreetMap contributors"; data turunan tetap ODbL (simpan di file terpisah); label "mungkin tidak lengkap" |
| OpenStreetMap / OpenFreeMap | Pakai | Peta dasar (panitia mengonfirmasi boleh), wajib atribusi, dengan tabel sebagai cadangan |
| InaRISK, BMKG | Tautan keluar saja | BMKG mewajibkan izin tertulis untuk integrasi; panitia menegaskan izin pihak ketiga adalah tanggung jawab peserta |
| API curah hujan, GADM | **Hindari** | Bisa terbaca sebagai peringatan dini tidak resmi; lisensi GADM non-komersial |

**Batas API:** 60 permintaan per menit, 5.000 per hari (reset pukul 07.00 WIB), login maksimal sekali per jam, semuanya **per App ID**. Hanya **A** yang memanggil API; yang lain bekerja dari `snapshot.sqlite`. Base URL resmi: `https://vsi.esdm.go.id/data`.

**Akses API hanya selama event** (dikonfirmasi panitia). Karena itu mode snapshot beku wajib ada, dan tile serta hasil GetFeatureInfo untuk area demo (Garut dan Semeru) disimpan sebagai cadangan.

**Perkiraan pemakaian:** riwayat rekomendasi sekitar 100 panggilan per gunung untuk satu tahun (15 laporan per halaman), Semeru sejak Juli 2024 sekitar 230 panggilan, kajian gerakan tanah sekitar 350 panggilan. Semuanya muat dalam kuota dua hari.

## 8. Cara kerja sistem

```
MAGMA API ──► Gerbang API Lensa (token tunggal, cache, batas kuota)      ← A
MAGMA WMS publik (pmbgi) ──► proxy + cache tile/legenda/GetFeatureInfo   ← A
                    │
                    ▼
            SQLite: data mentah + sumber + waktu terbit + waktu ambil
                    │
                    ▼
   Analisis data (Python):                                               ← B
   · Rekomendasi gunung api: versi · diff · ekstraksi field
   · Kajian gerakan tanah: kajian sekitar · lahan relokasi ·
     kasus mirip · kategori tindakan · gazetir desa
                    │
                    ▼
   API Lensa (FastAPI, JSON): status · rekomendasi · cek-titik ·         ← A
   zona-resmi · kajian-sekitar · kasus-mirip · desa · feed JSON/Atom
                    │
                    ▼
   Frontend: Jejak Rekomendasi · Peta Kajian Garut · Lembar Perubahan ·  ← D1
   Lembar Desa · Metode & Evaluasi · Kesesuaian Status · mode beku
   Desain, teks bahasa sederhana, riset pengguna, video                  ← D2
                    │
                    ▼
   Uji otomatis: kesesuaian status · ekstraksi · kata terlarang          ← B + D1
```

Frontend **hanya** memanggil API Lensa. Tidak ada panggilan langsung ke MAGMA atau ke WMS ESDM dari browser.

**Stack backend & data:** Python, FastAPI, SQLite, pandas, scikit-learn, sentence-transformers (multilingual-e5-small, dibundel di Docker), rank_bm25, pytest, pip-audit, cyclonedx-py, Docker, Caddy (HTTPS).

**Stack frontend:** pilih yang paling dikuasai D1, jangan belajar framework baru sekarang.
- Kalau terbiasa React: Vite + React + TypeScript + Tailwind + Leaflet (atau MapLibre), plus `npm audit`.
- Kalau tidak: HTML dari server (Jinja2) + Tailwind + sedikit JavaScript + Leaflet.

Uji tampilan memakai Playwright. **Semua lisensi diverifikasi ulang sebelum submit.**

## 9. Fitur bertingkat

**Aturan main:** fitur Pembeda baru dikerjakan setelah semua Wajib berjalan. Pada **Sabtu 17.00 (Checkpoint 2)**, "Kalau sempat" dicoret kalau Wajib belum selesai.

| Tingkat | Fitur | Pemegang |
|---|---|---|
| **Wajib** | W1 Gerbang API + token tunggal + cache + snapshot | A |
| | W2 Status resmi + gagal-tertutup + mode snapshot beku | A (data) + D1 (banner) |
| | W3 Jejak Rekomendasi Semeru: versi, sorotan perubahan, field terstruktur, layer `ga_rek` + legenda | B (data) + A (API) + D1 (tampilan) + D2 (desain) |
| | W4 Peta Kajian Garut: layer ZKGT + prakiraan bulan ini, klik titik → kelas zona resmi + kajian sekitar + tanda lahan relokasi + rekomendasi asli | B (data) + A (API, proxy WMS) + D1 + D2 |
| | W5 Evaluasi ekstraksi rekomendasi (semua versi dilabel) | B |
| | W6 Uji kesesuaian status + kata terlarang + halaman "N/N cocok" | B (uji data & feed) + D1 (uji tampilan) + A (jadwal di server) |
| | W7 Atribusi, keamanan, `.env.example`, pip-audit, npm audit, SBOM, `AI_USAGE.md` | A (+ D1 untuk frontend) |
| | W8 Minimal satu suara pengguna (atau catatan jujur) | D2 |
| | W9 Video 3 menit + `docker compose up` + RUNBOOK | D2 (video) + A (Docker, RUNBOOK) |
| | W10 Proxy + cache WMS harian (tile, legenda, GetFeatureInfo) untuk area Garut dan Semeru, dengan stempel waktu | A |
| | W11 Git sejak awal + deploy dengan URL publik yang mudah dibuka juri | A (+ semua commit) |
| | W12 Sistem desain sederhana + semua teks antarmuka dalam bahasa sederhana, konsisten di semua halaman | D2 (desain, teks) + D1 (implementasi) |
| **Pembeda** | P1 Kasus mirip (embedding e5 vs BM25) + presisi@3 | B |
| | P2 Lembar Perubahan (cetak, tanggal, QR) | B (data) + D1 + D2 |
| | P3 Feed JSON/Atom + halaman dokumentasi feed | B (isi) + A (endpoint) + D1 (halaman) |
| | P4 Jenis tindakan terbanyak di Garut + evaluasi kategori | B (+ D2 bantu label ganda) |
| | P5 Jejak Rekomendasi untuk 3–5 gunung lain (+ Marapi jika ada datanya) | B |
| | P6 `SCHEMA_PROPOSAL.md` | B |
| | P7 **Cek titik terhadap zona rekomendasi resmi** (`ga_rek`, GetFeatureInfo) | B (logika) + A (endpoint) + D1 (form) |
| | P8 Pencarian desa dengan kode wilayah Kemendagri | B (gazetir) + A (endpoint) + D1 |
| | P9 **Lembar Desa** (template cetak dari data Aha 2) | B (data) + D1 + D2 |
| | P10 **Layer fasilitas penting** + panel "fasilitas di sekitar titik" dengan kelas zona resmi | A (tarik OSM) + B (cocokkan zona) + D1 (layer, filter, panel) |
| | P11 **Daftar Fasilitas untuk BPBD** (cetak + CSV) | B (data) + D1 + D2 |
| | P12 **"Lihat untuk lokasi saya sekarang"** (GPS sekali, tidak disimpan → Lembar Desa titik itu) | A (endpoint POST) + D1 |
| **Kalau sempat** | Titik kumpul tercatat OSM, berlabel tidak resmi, tanpa rute (A + D1) · **Mode Admin BPBD** tanpa siaran massal (A + D1 + D2) · **Ikuti tempat + Web Push setelah persetujuan BPBD** (A: VAPID & pengiriman; D1: service worker, tombol, riwayat) · **Bagikan ke WhatsApp** (D1) · Pembanding field jarak dengan poligon CAP VEN (B) · uji pemahaman kecil 5–8 orang (D2) · cek aksesibilitas WCAG dasar (D1) | — |
| **Dicoret** | Notifikasi ntfy, chatbot/Cari LLM, statistik pembanding gempa, evaluasi parser gempa besar, hitungan nasional yang butuh tarikan data besar, Telegram, rute evakuasi ke "tempat aman", pengumuman/siaran langsung ke warga atau fasilitas, pengiriman ke nomor HP (WhatsApp/SMS), pelacakan lokasi terus-menerus, skor risiko, data hujan | — |

> Web Push dan "jalur ke titik aman" dinyatakan **boleh** oleh panitia. "Jalur ke titik aman" tetap tidak diambil. Web Push dibangun 13 Des, hanya untuk "Ikuti tempat" setelah persetujuan BPBD.

> Angka gempa di kartu gunung cukup ditampilkan sebagai **kalimat asli + glosarium**. Parser gempa yang sudah ada tidak perlu dievaluasi besar-besaran.

## 10. Bukti dampak

1. **Suara pengguna asli (paling penting).** 1–3 orang dari BPBD Garut/Lumajang, perangkat Desa Tangguh Bencana, pengelola pendakian, atau relawan, dengan izin mengutip. Kirim pesan **malam ini**, karena akhir pekan kantor tutup. Voice note sudah cukup.
2. **Tugas terukur:**
   - "Apa yang berubah dari rekomendasi Semeru sejak [bulan]?" — waktu menjawab di MAGMA vs di Lensa.
   - "Kajian PVMBG apa saja di sekitar Desa X?" — waktu menjawab di MAGMA vs di Lensa.
3. **Kalau sempat:** uji pemahaman 5–8 orang, dilaporkan sebagai hitungan ("4 dari 5 benar"), bukan persen.
4. **Jalur adopsi:** rencana 30/60/90 hari + `SCHEMA_PROPOSAL.md`.

## 11. Alur demo 3 menit

**Aturan rekaman:** semua status, tanggal, dan angka diambil langsung dari data saat rekaman. Tampilkan stempel waktu rekaman di pojok layar. Siapkan rekaman cadangan 60 detik. Panitia meminta video yang **mudah dipahami orang awam**, jadi narasi memakai bahasa sehari-hari dan setiap istilah dijelaskan singkat.

| Waktu | Layar | Pesan |
|---|---|---|
| 0:00–0:20 | Kutipan kasus Marapi 2023 (dengan sumber) → Lensa | "Rekomendasi PVMBG ada, tapi tidak sampai ke SOP." |
| 0:20–1:10 | Jejak Rekomendasi Semeru: garis waktu, sorotan perubahan, field terstruktur, peta zona rekomendasi resmi → **Cek titik** sebuah koordinat contoh → unduh Lembar Perubahan → feed JSON dibaca contoh "sistem booking" | "Apa yang berubah dan kapan, apakah titik kita ada di zona rekomendasi resmi, dan semuanya siap dipakai pemegang SOP." |
| 1:10–2:00 | Peta Garut: "BPBD mau merelokasi warga Desa X" → cari desa → kelas ZKGT dan prakiraan bulan ini (resmi) → kajian sekitar, lahan relokasi, kasus mirip; stopwatch MAGMA vs Lensa → **cetak Lembar Desa** | "Semua informasi resmi PVMBG tentang satu titik dalam hitungan detik, lalu sampai ke warga lewat lembar yang dibacakan di desa." |
| 2:00–2:30 | Halaman Metode & Evaluasi | Akurasi ekstraksi, presisi kasus mirip, apa yang sengaja tidak dilakukan |
| 2:30–3:00 | "N/N cocok" + banner mode beku + kutipan pengguna (atau catatan jujur) + `SCHEMA_PROPOSAL.md` | "Status selalu sesuai MAGMA, dan skema ini bisa diadopsi PVMBG." Sebutkan satu kelemahan secara terbuka |

## 12. Penilaian jujur

Penilaian AI juri: **68/100** untuk rencana sebelumnya, dengan plafon sekitar 78–80. Dengan fokus baru (dua "aha" yang menjawab langsung bukti masalah, fitur lebih sedikit, mode beku, dan satu suara pengguna asli), kisaran **80-an awal** masuk akal kalau dieksekusi rapi. Semua angka ini tebakan. Yang pasti: **dua fitur yang tuntas mengalahkan sepuluh fitur setengah jadi**, dan **satu status yang salah tetap menggugurkan**.

---

# BAGIAN II — PERAN TIM

## 13. Ringkasan peran

Tim terdiri dari 4 orang: **1 backend, 1 data science, 2 frontend/UI-UX**. Tampilan dan pengalaman pengguna diberi dua orang karena juri menilai dari video, demo, dan kemudahan penggunaan.

| Peran | Fokus | Memegang |
|---|---|---|
| **A — Backend & Infrastruktur** | Data masuk dengan benar, API Lensa untuk frontend, proxy WMS, keamanan, deploy | W1, W2 (data), W6 (jadwal), W7, W9 (Docker), W10, W11; endpoint untuk W3, W4, P3, P7, P8 |
| **B — Data Science** (gunung api + gerakan tanah) | Rekomendasi sebagai data, kajian sekitar, kasus mirip, kategori, evaluasi, uji data | W3, W4, W5, W6 (uji data & feed), P1–P9 (bagian data) |
| **D1 — Frontend Engineer** | Membangun semua halaman, peta, lembar cetak, dan uji tampilan | W2 (banner), W3, W4, W6 (uji tampilan), W12 (implementasi), P2, P3 (halaman), P7, P8, P9 |
| **D2 — UI/UX Designer & Riset** | Desain, teks bahasa sederhana, riset pengguna, video | W8, W9 (video), W12 (desain, teks), desain W3/W4/P2/P9, label ganda P4 |

**Aturan bersama:**
- Hanya **A** yang memegang App ID, Secret Key, dan token.
- **B tidak menulis endpoint.** B menyerahkan fungsi Python dan tabel; A yang membungkusnya menjadi API.
- **Frontend hanya memanggil API Lensa**, tidak pernah memanggil MAGMA atau WMS ESDM langsung.
- Setiap orang harus bisa **menjelaskan kodenya sendiri** saat presentasi final, termasuk bagian yang dibuat dengan bantuan AI, dan mencatatnya di `AI_USAGE.md`.
- Satu repo, satu branch per peran, merge ke `main` lewat pull request kecil.
- **Git wajib dan riwayatnya dinilai.** Commit kecil dan sering dengan pesan jelas (contoh: `feat(rekomendasi): deteksi versi unik Semeru`). Jangan pernah commit `.env`, token, atau data kredensial.
- Laporan kemajuan singkat di grup tim setiap checkpoint.

---

## 14. A — Backend & Infrastruktur

**Tujuan:** semua data dari MAGMA masuk dengan benar, kuota tidak jebol, frontend mendapat API yang stabil, aplikasi aman, dan demo tetap berfungsi walaupun kredensial lomba sudah nonaktif.

### Tanggung jawab
1. **Gerbang API MAGMA**
   - Login sekali, token disimpan di server dan dipakai ulang (maksimal satu login per jam, pakai kunci agar tidak ada login ganda).
   - Pembatas 40 permintaan per menit, penghitung kuota harian, tangani error 429 dengan menunggu sesuai `Retry-After`.
   - Daftar endpoint yang boleh dipanggil (hanya yang ada di dokumentasi resmi). Lihat `MAGMA API Referensi untuk AI.md`.
   - Cache SQLite: `raw_json`, `source_endpoint`, `published_at`, `fetched_at`.
2. **Penarikan data** (urutan prioritas)
   - Jumat malam: status + tanggal berlaku, wilayah, semua kajian gerakan tanah (daftar + detail), laporan aktivitas Semeru beberapa bulan terakhir.
   - Sabtu pagi (kuota baru): riwayat laporan aktivitas Semeru sejak Juli 2024 + 3–5 gunung lain untuk satu tahun terakhir.
   - Bagikan `snapshot.sqlite` ke B **setiap jam**.
3. **API Lensa untuk frontend** (JSON, dengan validasi input dan pembatas sendiri)
   - `GET /api/status` dan `/api/status/{kode}` — status resmi + waktu berlaku + status kesegaran + mode beku.
   - `GET /api/rekomendasi/{kode}` — versi, sorotan perubahan, field terstruktur (dari tabel B).
   - `POST /api/cek-titik` — atribut zona `ga_rek`/KRB di koordinat (logika dari B, GetFeatureInfo lewat proxy).
   - `POST /api/zona-resmi` — kelas ZKGT dan prakiraan bulan ini di koordinat.
   - `GET /api/kajian-sekitar?lat&lon&radius_km` — kajian PVMBG terdekat + tanda lahan relokasi.
   - `GET /api/kasus-mirip/{id_kajian}` — tiga kasus mirip.
   - `GET /api/desa?q=` — pencarian desa dari gazetir B.
   - `GET /api/rekomendasi/{kode}/terkini.json` dan `/feed/perubahan-rekomendasi.atom` — feed terbuka.
   - Koordinat dikirim lewat body POST, bukan URL.
4. **Status dan mode beku**
   - Fungsi `status_resmi(kode)` yang dipakai semua endpoint.
   - Gagal-tertutup 15 menit.
   - **Mode snapshot beku** dengan banner "Data per [waktu]; akses API kompetisi telah berakhir", aktif otomatis kalau API tidak bisa diakses.
   - Jadwal uji kesesuaian di server (memakai gerbang yang sama, tanpa login tambahan).
5. **Proxy dan cache WMS resmi**
   - Proxy `/api/peta/...` untuk tile, legenda, dan GetFeatureInfo, supaya browser tidak memanggil server ESDM langsung (menghindari blokir firewall).
   - Sekali sehari, ambil tile `zkgt_indonesia` dan `prakiraan_2026_12` untuk area Garut, serta `ga_rek` dan `KRB_GA_2023_KSP` untuk area Semeru, di zoom terbatas (pola yang disetujui panitia: sekitar 25 tile per layer di zoom 12).
   - Simpan legenda dan hasil GetFeatureInfo dengan `fetched_at`. Jangan pernah menarik tile massal. Jangan pernah membuka URL WMS tanpa parameter.
6. **Keamanan dan kepatuhan**
   - `.env.example`, `.gitignore`, gitleaks sebagai pre-commit sejak commit pertama.
   - Header keamanan, validasi input, pembatas untuk endpoint Lensa sendiri.
   - `pip-audit` dan SBOM di CI; daftar komponen dibuat dari SBOM (gabung dengan SBOM frontend dari D1).
7. **Deploy**
   - **Uji koneksi ke `vsi.esdm.go.id` dari server deploy malam ini** (ada tim lain yang terkena timeout port 443). Kalau gagal, laporkan ke panitia dengan: mekanisme integrasi, path, parameter, IP publik mesin, dan tangkapan layar error.
   - HTTPS (Caddy), Docker Compose (backend + frontend) dengan model embedding di dalam image, `docker compose up` jalan dari mesin bersih.
   - URL publik yang mudah dibuka juri, paling lambat **Sabtu 17.00** walaupun isinya belum lengkap.

8. **Data fasilitas (OpenStreetMap)**
   - Tarik **sekali** lewat Overpass (atau ekstrak Geofabrik) untuk Garut dan Lumajang: rumah sakit, puskesmas/klinik, sekolah, kantor desa, titik kumpul. Simpan lokal (GeoJSON/SQLite) di file terpisah karena berlisensi ODbL.
   - Endpoint `GET /api/fasilitas?lat&lon&radius_km&jenis=` dan `GET /api/fasilitas/daftar.csv?...`.
9. **Admin BPBD** (kalau sempat, setelah Checkpoint 2)
   - Login admin (kata sandi ter-hash dari environment variable), sesi aman, pembatas percobaan login, log audit.
   - Endpoint persetujuan lembar dan Catatan BPBD, terpisah dari data PVMBG. Tidak ada fitur kirim massal.
10. **Lokasi saya sekarang** (P12): endpoint `POST /api/lembar-desa/titik` (koordinat di body), tanpa menyimpan koordinat di log atau database.
11. **Ikuti tempat + Web Push** (kalau sempat, setelah Admin BPBD jalan)
   - Kunci VAPID di environment variable; tabel langganan hanya berisi endpoint push + daftar tempat (maks. 5), tanpa data pribadi.
   - Pengiriman push **hanya** dipicu oleh persetujuan admin pada Lembar Desa tempat yang diikuti; simpan riwayat notifikasi untuk tampilan di aplikasi.
   - Endpoint berhenti berlangganan; pembatas untuk endpoint langganan.

### Hasil yang diserahkan
`snapshot.sqlite`, API Lensa + dokumentasi singkatnya, proxy dan cache WMS, mode beku, aplikasi live dengan HTTPS, CI hijau, `ENDPOINTS.md`, `RUNBOOK.md`, `SECURITY.md`, daftar komponen + lisensi.

### Selesai bila
- Log menunjukkan login ≤1×/jam dan tidak ada panggilan di luar daftar endpoint.
- Semua endpoint API Lensa mengembalikan bentuk JSON sesuai kontrak (bagian 18).
- Mode beku muncul dengan benar saat akses API dimatikan.
- Aplikasi jalan dari mesin bersih dengan satu perintah.

### Bergantung pada / diandalkan oleh
- **Jumat 23.00:** snapshot pertama untuk B + **contoh JSON semua endpoint** (data tiruan dengan bentuk final) untuk D1.
- **Sabtu 12.00:** endpoint asli siap dipakai D1.

---

## 15. B — Data Science (gunung api + gerakan tanah)

**Tujuan:** rekomendasi gunung api dan kajian gerakan tanah PVMBG menjadi data yang bisa dilacak, dicari berdasarkan lokasi, dibandingkan, dan dievaluasi, tanpa mengubah isi resminya. B juga menjaga uji kesesuaian data.

> B memegang beban terbesar di tim. Kalau waktu mepet, ikuti urutan prioritas di akhir bagian ini, dan laporkan di grup sebelum Checkpoint 2.

### Bagian 1 — Rekomendasi gunung api
1. **Versi rekomendasi**
   - Ambil field `rekomendasi` dari semua laporan aktivitas yang ditarik A.
   - Normalisasi teks (spasi, nomor butir, tanda baca), buat hash, simpan hanya versi unik beserta tanggal dan nomor laporan pertama/terakhir.
2. **Sorotan perubahan**
   - Bandingkan versi berurutan dengan `difflib`; tandai angka, arah, dan nama sungai yang berubah.
3. **Ekstraksi field terstruktur**
   - `jarak_km` (dengan konteks: radius atau sektoral), `sektor` (kamus 8 arah mata angin), `sungai` (nama setelah kata "sepanjang", "aliran", "Besuk", "Kali", dst.), `sasaran` (masyarakat, wisatawan, pendaki, pengunjung).
   - Gagal-tertutup: field yang tidak yakin → kosong, teks asli tetap tampil.
4. **Evaluasi ekstraksi**
   - Label manual **semua versi unik** rekomendasi gunung yang dipilih (perkiraan 40–80 versi).
   - Laporkan presisi & recall per field, plus contoh yang gagal.
   - Kalau sempat: bandingkan `jarak_km` dengan radius pada poligon CAP VEN untuk letusan di periode yang sama.
5. **Cek titik**
   - Fungsi `cek_titik(lat, lon)`: minta atribut `pmbgi:ga_rek` (dan `KRB_GA_2023_KSP`) lewat proxy WMS A, gabungkan dengan teks rekomendasi terbaru gunung terdekat. Atribut zona **apa adanya**, tanpa kesimpulan "aman/tidak aman".
6. **Feed dan skema**
   - Isi feed `terkini.json` dan `perubahan-rekomendasi.atom`: teks asli, field, sumber, waktu terbit, disclaimer, label "informasi turunan Lensa".
   - `SCHEMA_PROPOSAL.md`: usulan field untuk API PVMBG + angka akurasi.
7. **Jejak gunung lain** (P5): Semeru wajib; 3–5 gunung lain (+ Marapi jika ada datanya) setelah Semeru selesai.

### Bagian 2 — Kajian gerakan tanah
1. **Data kajian**
   - Normalisasi nama wilayah dan koordinat; cocokkan jumlah kajian Garut dengan daftar di situs MAGMA (harus sama).
   - Tandai **kajian kelayakan lahan relokasi** dari judul dan isi ("lahan relokasi", "huntap", "calon lahan").
2. **Pencarian spasial dan zona resmi**
   - Fungsi `kajian_sekitar(lat, lon, radius_km)` dengan jarak haversine, urut dari yang terdekat.
   - Fungsi `zona_resmi(lat, lon)`: atribut kelas `pmbgi:zkgt_indonesia` dan `pmbgi:prakiraan_2026_12` lewat proxy WMS A, dikembalikan **apa adanya** + sumber + waktu pembaruan.
3. **Gazetir desa** (P8)
   - Kode wilayah Kemendagri sampai desa (cek lisensi dataset), dengan titik acuan desa dari sumber berlisensi jelas (misalnya OpenStreetMap). Endpoint wilayah MAGMA dipakai untuk provinsi–kecamatan.
4. **Kasus mirip** (P1)
   - Embedding multilingual-e5-small (ingat awalan `query:` / `passage:`) atas judul + deskripsi singkat + kerentanan; bandingkan dengan BM25.
   - Evaluasi presisi@3 pada 15 kueri, dinilai dua orang (B + D2).
5. **Jenis tindakan terbanyak di Garut** (P4)
   - Pecah rekomendasi per butir, kategori berbasis aturan. Draf kategori: relokasi; larangan/pembatasan membangun; drainase dan air; penataan/perkuatan lereng; vegetasi; pemantauan saat hujan; sosialisasi dan rambu; kajian lanjutan; penanganan darurat/infrastruktur; kelayakan lahan relokasi.
   - Label 100–120 butir (sebagian dilabel ganda bersama D2), hitung presisi & recall dan kappa. Ditulis sebagai hitungan, dengan label "kategori bantu Lensa, bukan klasifikasi resmi PVMBG".
6. **Data Lembar Desa** (P9): satu fungsi yang mengumpulkan zona resmi, rekomendasi berlaku, kajian sekitar, dan fasilitas sekitar untuk satu desa/titik.
7. **Fasilitas di zona resmi** (P10, P11)
   - Cocokkan fasilitas **kesehatan** (rumah sakit, puskesmas/klinik) di Garut dan sekitar Semeru dengan kelas zona resmi lewat GetFeatureInfo (proxy A), **sekali**, lalu simpan. Batasi ke fasilitas kesehatan agar permintaan ke WMS tetap sedikit; sekolah dan kantor desa cukup ditampilkan lokasinya.
   - Hitungan deskriptif, misalnya "3 puskesmas berada di zona kerentanan Menengah (resmi PVMBG)". Tanpa kata "berisiko" atau "prioritas".
   - Fungsi `fasilitas_sekitar(lat, lon, radius_km, jenis)`.

### Bagian 3 — Uji data (QA)
- Uji kesesuaian status pada data dan feed (nilai status yang dikirim API Lensa sama dengan respons MAGMA).
- Uji bahwa atribut GetFeatureInfo diteruskan persis sama dengan respons aslinya.
- Uji golden untuk ekstraksi field dan kategori.
- Pemeriksa kata terlarang untuk teks buatan Lensa di feed dan Lembar (bersama D1 untuk halaman).

### Dokumen
`EVALUATION.md` (rekomendasi + gerakan tanah), `SCHEMA_PROPOSAL.md`, `DATA.md` (sumber, lisensi, atribusi).

### Hasil yang diserahkan
Tabel `rekomendasi_versi`, `rekomendasi_field`, `kajian`, `rekomendasi_butir`, `kasus_mirip`, `desa`; fungsi `cek_titik()`, `zona_resmi()`, `kajian_sekitar()`, `data_lembar_desa()`; isi feed; `evaluation.json`; tiga dokumen di atas; uji data.

### Selesai bila
- Semua versi rekomendasi Semeru tersimpan dan perubahannya tersorot dengan benar.
- Jumlah kajian Garut cocok dengan MAGMA; klik titik menghasilkan daftar kajian sekitar yang benar.
- Akurasi ekstraksi, presisi@3, dan akurasi kategori tercatat, termasuk kesalahannya.
- Uji data hijau.

### Urutan prioritas kalau waktu mepet
1. Versi + diff + ekstraksi Semeru (W3) → 2. `kajian_sekitar` + `zona_resmi` + tanda relokasi (W4) → 3. evaluasi ekstraksi (W5) + uji data (W6) → 4. `cek_titik` (P7) → 5. kasus mirip (P1) → 6. data Lembar Desa (P9) → 7. gazetir desa (P8) → 8. kategori Garut (P4) → 9. feed + skema (P3, P6) → 10. gunung lain (P5).

### Bergantung pada / diandalkan oleh
- Butuh snapshot dari **A** (Jumat 23.00) dan riwayat panjang Semeru (Sabtu pagi).
- **A** butuh fungsi dan tabel paling lambat **Sabtu 10.00** untuk dibungkus menjadi API.

---

## 16. D1 — Frontend Engineer

**Tujuan:** dua momen "aha" bisa dicoba juri dengan lancar di URL publik, tampil rapi di laptop dan HP, dan patuh aturan di setiap layar.

### Tanggung jawab
1. **Kerangka aplikasi**
   - Pilih stack yang paling dikuasai (lihat bagian 8). Routing, layout, komponen dasar sesuai sistem desain D2.
   - Lapisan pemanggil API Lensa + **mode data tiruan** yang bentuknya persis kontrak (bagian 18), supaya bisa mulai sebelum backend siap.
2. **Halaman Jejak Rekomendasi**
   - Kartu status resmi, "Yang diminta PVMBG" (verbatim), garis waktu versi, tampilan diff berdampingan dengan sorotan, field terstruktur dengan label "informasi turunan".
   - Peta zona `ga_rek` + legenda (lewat proxy A), form **Cek titik** (input koordinat dan klik peta).
3. **Halaman Peta Kajian Garut**
   - Peta dengan layer ZKGT dan prakiraan bulan ini (sakelar + legenda resmi), klik titik atau cari desa.
   - Panel kelas zona resmi, daftar kajian sekitar dengan tanda lahan relokasi, kasus mirip, jenis tindakan terbanyak.
   - **Tabel pengganti** untuk semua isi peta (aksesibilitas dan cadangan bila peta gagal).
   - **Layer fasilitas penting** dengan filter per jenis (rumah sakit, puskesmas/klinik, sekolah, kantor desa) dan panel "Fasilitas di sekitar titik" + kelas zona resmi; tombol **Daftar Fasilitas untuk BPBD** (cetak + unduh CSV).
   - Kalau sempat: layer titik kumpul tercatat dengan label tidak resmi; halaman **Admin BPBD** sederhana.
   - Tombol **"Lihat untuk lokasi saya sekarang"** (minta izin GPS sekali, kirim lewat POST, tampilkan Lembar Desa titik itu; jangan simpan koordinat di URL atau penyimpanan browser).
   - Kalau sempat: tombol **"Ikuti tempat ini"** + halaman "Tempat yang saya ikuti" (maks. 5, nama sendiri, riwayat notifikasi, berhenti mengikuti) + service worker Web Push; tombol **"Bagikan ke WhatsApp"** (tautan berisi pesan + URL lembar) pada lembar yang sudah disetujui.
4. **Lembar Perubahan dan Lembar Desa**
   - CSS cetak, 1 halaman A4, tanggal cetak mencolok, QR ke versi terkini, "cek MAGMA", disclaimer. Diuji dicetak hitam-putih.
5. **Halaman pendukung**: Metode & Evaluasi, Kesesuaian Status ("N/N cocok"), dokumentasi Feed & API, Tentang.
6. **Komponen wajib di semua halaman**
   - Footer atribusi ("Sumber: MAGMA Indonesia, PVMBG", waktu terbit, disclaimer).
   - Banner mode beku dan banner "status tidak dapat diverifikasi".
   - Kutipan PVMBG ditandai `data-verbatim` dan tidak diubah.
   - Tidak ada logo PVMBG/Badan Geologi/ESDM; tidak ada status atau tanggal yang diketik manual; semua teks MAGMA di-escape.
7. **Uji tampilan (QA)**
   - Playwright: status yang tampil di setiap halaman sama dengan respons API; atribut zona tampil apa adanya.
   - Pemeriksa kata terlarang di halaman hasil render (kecualikan blok `data-verbatim`).
   - `npm audit` (jika memakai npm) dan SBOM frontend untuk A.
8. **Kualitas tampilan**
   - Responsif (laptop dan HP), cepat di sinyal lemah, tombol ≥44 px, fokus keyboard terlihat, heading berurutan.

### Hasil yang diserahkan
Kode frontend, semua halaman, dua template cetak, uji Playwright, SBOM frontend.

### Selesai bila
- Dua alur "aha" bisa dijalankan dari awal sampai akhir di URL publik dengan data asli.
- Uji kesesuaian tampilan dan kata terlarang hijau.
- Lembar Perubahan dan Lembar Desa muat 1 halaman A4.

### Bergantung pada / diandalkan oleh
- **Jumat 23.00:** wireframe + sistem desain dari D2; contoh JSON dari A.
- **Sabtu 12.00:** berganti dari data tiruan ke API asli.

---

## 17. D2 — UI/UX Designer & Riset

**Tujuan:** staf BPBD, pengelola wisata, dan perangkat desa memahami isi Lensa dalam hitungan detik, dan tim punya bukti dari pengguna asli.

### Tanggung jawab
1. **Desain (malam ini)**
   - Wireframe dua alur utama: (1) Jejak Rekomendasi Semeru → Cek titik → Lembar Perubahan; (2) Peta Garut → klik/cari desa → zona resmi + kajian sekitar + kasus mirip → Lembar Desa.
   - Sistem desain sederhana: warna, tipografi, jarak, komponen kartu, label, tombol, footer atribusi, banner.
   - Warna level gunung mengikuti MAGMA. **Jangan** memakai merah/hijau untuk menyiratkan "bahaya/aman" di luar status resmi; warna legenda layer mengikuti legenda resmi.
   - Desain layar HP untuk dua alur utama.
2. **Teks antarmuka (bahasa sederhana)**
   - Judul, petunjuk, label tombol, penjelasan istilah (kutip dari Glosarium MAGMA dengan tautan), label kosong yang jujur, disclaimer, isi Lembar Desa dan Lembar Perubahan.
   - Pastikan tidak ada kata terlarang di teks buatan Lensa.
   - Teks label data OpenStreetMap ("mungkin tidak lengkap"), label titik kumpul tidak resmi, dan alur Admin BPBD (kalau dikerjakan).
   - Teks izin lokasi ("Lokasi hanya dipakai sekali untuk menampilkan informasi di titik ini dan tidak disimpan"), teks notifikasi, dan pesan "Bagikan ke WhatsApp".
3. **Riset pengguna**
   - Kirim pesan **malam ini** lewat kanal resmi ke BPBD Garut/Lumajang, Destana, pengelola pendakian, atau relawan; minta voice note dan izin mengutip. Naskah wawancara: Lampiran A di `Lensa MAGMA perbaikan dan inovasi.md`.
   - Ukur dua tugas: "apa yang berubah dari rekomendasi Semeru" dan "kajian di sekitar Desa X", MAGMA vs Lensa.
   - Kalau sempat: uji pemahaman 5–8 orang, dilaporkan sebagai hitungan.
   - Uji kegunaan cepat bersama D1 di Sabtu sore (2–3 orang mencoba alur, catat di mana mereka bingung).
4. **Bantu data science**
   - Label ganda kategori tindakan (P4) dan penilaian presisi@3 kasus mirip (P1) bersama B.
5. **Video dan presentasi**
   - Naskah mengikuti alur demo bagian 11, **dengan bahasa untuk orang awam**; rekam dengan stempel waktu; cadangan 60 detik; edit dan subtitle.
   - Slide "Suara pengguna", slide alur demo, diagram rantai dampak (bagian 2A), gambar untuk README.

### Hasil yang diserahkan
Wireframe dan sistem desain, semua teks antarmuka, hasil riset pengguna (kutipan berizin atau catatan jujur), video, slide, aset README.

### Selesai bila
- D1 bisa membangun semua halaman tanpa menebak tampilan.
- Ada minimal satu suara pengguna sasaran, atau catatan jujur bahwa belum ada.
- Video ≤3 menit selesai dan diuji dari tautan publik.

### Bergantung pada / diandalkan oleh
- D1 butuh wireframe dan sistem desain paling lambat **Jumat 23.00** (versi kasar cukup), versi rapi **Sabtu 10.00**.

---

## 18. Kontrak data dan API

Disepakati **Jumat 21.30–22.00**, supaya tidak ada yang menunggu. A membuat contoh JSON untuk setiap endpoint; D1 memakainya sebagai data tiruan.

| Dari → Ke | Isi | Bentuk |
|---|---|---|
| A → B | Data mentah + `fetched_at` + `source_endpoint` | `snapshot.sqlite` tiap jam |
| B → A | Versi, field, kajian, butir, kasus mirip, desa; fungsi `cek_titik()`, `zona_resmi()`, `kajian_sekitar()`, `data_lembar_desa()` | Tabel SQLite + modul Python |
| A → D1 | Semua endpoint API Lensa (bagian 14 butir 3) + proxy peta | JSON + contoh respons di `docs/kontrak/` |
| D2 → D1 | Wireframe, sistem desain, semua teks antarmuka | Figma/gambar + file teks |
| B → D1 | Angka evaluasi untuk halaman Metode | `evaluation.json` |

Setiap respons API Lensa yang berisi data bencana wajib membawa: `sumber`, `diterbitkan`, `diambil`, `kedaluwarsa` (true/false), dan, untuk informasi turunan, `turunan: true`.

---

## 19. Jadwal per peran

### Jumat, 11 Desember

| Jam | A (Backend) | B (Data Science) | D1 (Frontend) | D2 (UI/UX & Riset) |
|---|---|---|---|---|
| 21.30–22.00 | **Semua:** baca dokumen ini, kunci cakupan, buat repo + `.gitignore` + gitleaks + `.env.example` + `AI_USAGE.md` (commit pertama), sepakati kontrak API | | | |
| 22.00–00.00 | **Uji koneksi dari server deploy**; gerbang API + token tunggal + cache; tarik status, wilayah, gerakan tanah, laporan Semeru terbaru; contoh JSON semua endpoint | Skrip versi rekomendasi + diff; kamus arah & pola sungai; normalisasi kajian Garut + tanda relokasi | Kerangka aplikasi, layout, mode data tiruan, uji tampil layer WMS lewat proxy sederhana | **Kirim pesan ke calon pengguna**; wireframe dua alur (kasar); sistem desain dasar |
| 00.00–01.00 | Snapshot pertama; `status_resmi()`; mode beku; cache WMS pertama | Ekstraksi field versi pertama; `kajian_sekitar()` | Halaman Jejak Rekomendasi (data tiruan) | Teks antarmuka utama; desain kartu & footer |
| 01.00–07.00 | **Tidur.** Jangan tarik arsip besar; kuota baru mulai 07.00 | | | |

### Sabtu, 12 Desember

| Jam | A (Backend) | B (Data Science) | D1 (Frontend) | D2 (UI/UX & Riset) |
|---|---|---|---|---|
| 07.00–10.00 | Tarik riwayat Semeru sejak Jul 2024 + 3–5 gunung lain; mulai bungkus endpoint | Versi + diff pada data asli; label versi; `zona_resmi()` | Halaman Peta Garut (data tiruan); komponen footer & banner | Versi rapi wireframe + desain HP; tindak lanjut kontak pengguna |
| **10.00** | B serahkan fungsi & tabel pertama ke A | | | |
| 10.00–12.00 | Endpoint asli: status, rekomendasi, kajian sekitar, zona resmi; CI (pytest, pip-audit, SBOM); Dockerfile | Evaluasi ekstraksi; uji data; `cek_titik()` | Integrasi endpoint asli; tampilan diff | Label ganda bersama B; teks Lembar Desa & Lembar Perubahan |
| **12.00** | **Checkpoint 1:** Jejak Semeru + Peta Garut jalan dengan data nyata | | | |
| 12.00–17.00 | Endpoint cek titik, kasus mirip, desa, feed; deploy HTTPS dengan URL publik; uji gagal-tertutup & mode beku | Kasus mirip + presisi@3; data Lembar Desa; gazetir desa; mulai kategori Garut | Form Cek titik; Lembar Perubahan & Lembar Desa (cetak); halaman Metode & Kesesuaian Status | Uji kegunaan cepat dengan D1; wawancara/voice note pengguna; tugas terukur MAGMA vs Lensa |
| **17.00** | **Checkpoint 2:** semua Wajib hijau dan URL deploy bisa dibuka; kalau belum, "Kalau sempat" dicoret | | | |
| 18.00–22.00 | Keamanan: header, validasi, gitleaks, `SECURITY.md` | Kategori Garut + evaluasi; feed; `SCHEMA_PROPOSAL.md` | Uji Playwright (kesesuaian + kata terlarang); responsif HP; perbaikan dari uji kegunaan | Slide suara pengguna; diagram rantai dampak; draf naskah video |
| 22.00–01.00 | Perbaiki bug | Jejak gunung lain (P5) / pembanding CAP VEN (kalau sempat) | Polish tampilan; aksesibilitas dasar | Kutipan berizin; aset README |

### Minggu, 13 Desember

| Jam | A (Backend) | B (Data Science) | D1 (Frontend) | D2 (UI/UX & Riset) |
|---|---|---|---|---|
| 07.00–10.00 | Uji kesesuaian + audit final; daftar komponen dari SBOM; `ENDPOINTS.md`, RUNBOOK | `EVALUATION.md`, `DATA.md` | Perbaikan akhir tampilan; `npm audit` | Gladi demo di URL publik; finalisasi naskah |
| 10.00–13.00 | **Semua:** rekam video + cadangan 60 detik. **Kode dibekukan pukul 13.00** | | | |
| 13.00–16.00 | Perbaikan kritis saja | README bagian data & evaluasi | README bagian fitur & tangkapan layar | Edit video + subtitle; teks submission |
| 16.00–18.00 | **Semua:** buka semua tautan di jendela incognito; uji kesesuaian terakhir; uji mode beku; foto layar CI hijau | | | |
| **18.00–20.00** | **SUBMIT** (batas resmi dari panitia: **13 Desember pukul 23.59 WIB**; sisa waktu hanya cadangan). Mekanisme pengumpulan menunggu pengumuman panitia | | | |

## 20. Checklist sebelum submit

- [ ] Semua status di semua tampilan sama dengan MAGMA (uji kesesuaian hijau, tangkapan layar tersimpan).
- [ ] Mode snapshot beku diuji dan bannernya jelas.
- [ ] Layer WMS resmi memakai nama lengkap `pmbgi:...`, ada legenda, sumber, dan waktu pembaruan; tidak ada penarikan tile massal.
- [ ] Atribut zona dari GetFeatureInfo ditampilkan apa adanya, tanpa kesimpulan "aman/tidak aman".
- [ ] Informasi turunan (field, kategori, kasus mirip) berlabel "Informasi turunan Lensa, bukan informasi resmi PVMBG".
- [ ] Folder `.git` ikut dikumpulkan; riwayat commit rapi dan tidak berisi rahasia.
- [ ] URL deploy publik bisa dibuka juri tanpa langkah tambahan.
- [ ] Tidak ada status atau tanggal yang diketik manual di aplikasi, video, atau slide.
- [ ] Setiap tampilan (termasuk Lembar Perubahan dan feed) punya sumber, waktu terbit, dan disclaimer.
- [ ] Data fasilitas dan titik kumpul berlabel "OpenStreetMap, mungkin tidak lengkap / belum tentu ditetapkan BPBD"; atribusi OSM ada.
- [ ] Koordinat dari "Lokasi saya sekarang" tidak tersimpan di log, database, URL, atau penyimpanan browser.
- [ ] Kalau Web Push dibuat: hanya terkirim setelah persetujuan BPBD; langganan tanpa data pribadi; ada berhenti mengikuti dan riwayat di aplikasi.
- [ ] Tidak ada fitur kirim/siaran massal; kalau Admin BPBD dibuat: login wajib, kata sandi ter-hash, log audit, Catatan BPBD terpisah dari data PVMBG.
- [ ] Lembar Perubahan dan Lembar Desa punya tanggal cetak, QR, "cek MAGMA", dan disclaimer; tanpa kesimpulan "aman/tidak aman".
- [ ] README dan slide memuat diagram rantai dampak ke ketangguhan masyarakat (bagian 2A).
- [ ] Tidak ada kata terlarang di teks buatan Lensa.
- [ ] Token tunggal; CI tidak login sendiri.
- [ ] Tidak ada rahasia di repo atau riwayat git; `.env.example` ada.
- [ ] HTTPS aktif; validasi input; tidak ada fungsi admin/unggah tanpa login.
- [ ] Hasil `pip-audit` dilampirkan; daftar komponen (nama, versi, sumber, lisensi) dari SBOM; model embedding dan layanan peta tercantum.
- [ ] `AI_USAGE.md` lengkap per peran.
- [ ] Dokumentasi: nama, masalah, fitur, cara kerja, pemanfaatan MAGMA API, teknologi, instalasi, tautan repo.
- [ ] Video ≤3 menit, data asli, stempel waktu.
- [ ] Setiap anggota bisa menjelaskan kodenya sendiri.

## 21. Jangan klaim

- "Pertama di Indonesia", "sudah diadopsi BPBD", "real-time", "mencegah bencana".
- Persen dari sampel kecil (n=5).
- "Desa aman", "aktivitas tinggi", "berisiko", "prioritas".
- Bahwa Lensa adalah kanal peringatan, atau bahwa MAGMA gagal. Posisi kita: **pelengkap** MAGMA yang membuat rekomendasinya bisa dipakai.

## 22. File terkait

- `Lensa MAGMA perbaikan dan inovasi.md` — riset lengkap: sumber, pertanyaan juri, naskah wawancara pengguna (Lampiran A).
- `parse_var.py` + `test_parse_var.py` — parser kalimat gempa (cukup dipakai apa adanya; tidak dievaluasi besar).
