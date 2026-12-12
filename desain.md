# Lensa MAGMA — Panduan Desain (desain.md)

Versi 1.0 · 13 Desember 2026 · Pemegang: D2 (UI/UX) · Pelaksana: D1 (Frontend)

> Dokumen ini menjelaskan **rasa**, **token**, **komponen**, dan **tata letak** Lensa MAGMA versi desktop.
> Tujuannya supaya D1 bisa membangun tanpa menebak, dan supaya hasilnya terasa hangat dan hidup, tidak kaku seperti situs pemerintah biasa, tetapi tetap bisa dipercaya.

---

## 1. Arah desain dalam satu kalimat

**"Lanskap yang tenang, kutipan yang jelas."**
Lensa terasa seperti membuka buku panduan alam yang dirawat dengan baik: latar hijau tua yang dalam, ilustrasi gunung berlapis, huruf besar yang ramah. Begitu teks resmi PVMBG muncul, gayanya langsung berubah menjadi serif miring yang tenang, sehingga pembaca tahu "ini kata-kata PVMBG, bukan kata-kata Lensa".

### Apa yang kita ambil dari referensi

| Referensi | Yang diambil | Yang **tidak** diambil |
|---|---|---|
| **Earth.fm** | Hijau hutan + aksen kuning-lime yang segar; campuran huruf sans tebal dan serif miring; ilustrasi lanskap berlapis; kartu "pemutar" yang melayang di atas foto/ilustrasi; kartu kategori bergambar dengan sudut membulat besar; nada ramah | Tumpukan kartu miring warna-warni (terlalu main-main untuk informasi bencana); foto orang |
| **Reboot Earth** | Judul raksasa warna krem di atas latar gelap; garis tipis vertikal di sisi kanan berisi penanda waktu; tombol bulat dengan panah; nuansa sinematik | Gambar 3D fantasi dan foto bencana; label ALL-CAPS dengan spasi lebar di mana-mana |

### Kenapa arah ini cocok untuk Lensa

1. **Penggunanya orang awam** (staf BPBD, perangkat desa, pengelola pendakian). Desain yang hangat menurunkan rasa takut membuka informasi kebencanaan.
2. **Lensa bukan kanal peringatan.** Kalau warna merah dan sirene dipakai di mana-mana, pengguna bisa mengira Lensa sumber peringatan. Hijau tenang menegaskan bahwa Lensa adalah *alat baca*, bukan alarm.
3. **Kepercayaan datang dari kejelasan sumber.** Perbedaan gaya huruf antara teks resmi dan teks Lensa adalah inti identitas visual kita.

---

## 2. Lima prinsip

1. **Resmi terlihat resmi.** Semua teks asli PVMBG memakai serif miring di "kartu kutipan". Tidak ada pengecualian.
2. **Satu layar, satu pertanyaan.** Setiap halaman dibuka dengan pertanyaan yang memang ditanyakan pengguna ("Apa yang berubah?", "Ada kajian apa di sekitar desa ini?"), bukan dengan nama fitur.
3. **Hangat tanpa menghibur berlebihan.** Ilustrasi, sudut membulat, dan kalimat yang ramah boleh. Lelucon, emoji, dan animasi berlebihan tidak.
4. **Warna punya arti.** Warna status hanya dipakai untuk status resmi MAGMA. Warna merek tidak pernah menyiratkan "aman" atau "bahaya".
5. **Selalu ada jalan pulang ke sumber.** Di setiap layar ada sumber, waktu terbit, dan tautan ke MAGMA.

---

## 3. Token desain

### 3.1 Warna

| Token | Hex | Peran | Catatan |
|---|---|---|---|
| `hutan` | `#0E3B2E` | Latar gelap utama (hero, footer, panel peta), teks di permukaan terang | Warna identitas. Pengganti hitam |
| `lumut` | `#1F5A44` | Latar gelap kedua, hover tombol gelap, garis ilustrasi | |
| `pakis` | `#D8EE6A` | Aksen: tombol utama di latar gelap, sorotan "Berubah", penanda aktif | Lime, **bukan** kuning status. Jangan dipakai sebagai titik/badge kecil di dekat badge status |
| `embun` | `#F2F5EE` | Latar halaman terang | Abu kehijauan yang sejuk, bukan krem |
| `kertas` | `#FFFFFF` | Kartu, panel, lembar cetak | |
| `krem` | `#F4EFDC` | Teks besar di atas `hutan` (seperti Reboot Earth) | Hanya untuk teks di latar gelap |
| `batu` | `#5E6B63` | Teks kedua (keterangan, waktu) | Kontras 5,4:1 di `embun` |
| `garis` | `#D5DDD3` | Garis pemisah, border kartu | |
| `kutipan` | `#E9F0E4` | Latar kartu kutipan PVMBG di permukaan terang | Diberi garis kiri `lumut` 4px |
| `turunan` | `#6B4E8C` | Teks + garis putus-putus label "Informasi turunan Lensa" | |
| `turunan-muda` | `#F1ECF6` | Latar label turunan | |
| `beda-hapus` | `#F7DFC0` | Latar kata yang dihapus pada sorotan perubahan | Selalu dicoret juga |
| `beda-tambah` | `#D3E6F5` | Latar kata baru pada sorotan perubahan | Selalu ditebalkan juga |
| `tautan` | `#1D4F7A` | Tautan teks di permukaan terang | |

**Warna status level gunung api** diambil dari MAGMA dan **hanya** dipakai di komponen `BadgeStatus` dan legenda resmi. Badge selalu berisi teks level, tidak pernah hanya warna.

**Warna layer peta** (ZKGT, prakiraan, zona rekomendasi, KRB) selalu mengikuti legenda resmi dari GetLegendGraphic. Jangan diubah agar cocok dengan palet merek.

**Larangan warna:**
- Jangan memakai merah atau hijau terang untuk menyiratkan "bahaya/aman".
- Jangan memakai `pakis` sebagai satu-satunya penanda arti (misalnya titik kecil berwarna tanpa teks).
- Jangan memberi warna gradasi pada latar kartu hanya sebagai hiasan.

### 3.2 Tipografi

Tiga keluarga huruf, masing-masing dengan satu tugas jelas:

| Peran | Huruf | Dipakai untuk |
|---|---|---|
| **Suara Lensa — display** | **Bricolage Grotesque** (700–800) | Judul halaman, judul seksi, angka besar. Rapat, ramah, sedikit "bergaya tangan" |
| **Suara Lensa — teks** | **Plus Jakarta Sans** (400–700) | Isi, tombol, label, navigasi, tabel |
| **Suara PVMBG** | **Source Serif 4** *Italic* (isi kutipan) dan Regular (atribut zona) | **Hanya** teks asli PVMBG dan atribut peta resmi |

> Inilah "trik Earth.fm" versi Lensa: momen serif miring yang cantik bukan hiasan, tapi penanda bahwa yang dibaca adalah kalimat resmi PVMBG.

**Skala (desktop, rasio ±1,25):**

| Token | Ukuran / tinggi baris | Huruf | Contoh |
|---|---|---|---|
| `display-xl` | 88 / 92, tracking −3% | Bricolage 800 | Judul hero Beranda |
| `display-l` | 56 / 60, tracking −2% | Bricolage 800 | Judul halaman ("Gunung Semeru") |
| `h2` | 36 / 42, tracking −1% | Bricolage 700 | Judul seksi ("Apa yang berubah?") |
| `h3` | 22 / 30 | Plus Jakarta 700 | Judul kartu |
| `body-l` | 19 / 30 | Plus Jakarta 400 | Paragraf pembuka |
| `body` | 16 / 26 | Plus Jakarta 400 | Teks isi |
| `small` | 14 / 22 | Plus Jakarta 500 | Keterangan, waktu |
| `quote-l` | 24 / 38 | Source Serif 4 Italic | Kutipan PVMBG utama |
| `quote` | 18 / 30 | Source Serif 4 Italic | Kutipan di kartu |

**Aturan:**
- Panjang baris maksimal ±72 karakter untuk teks isi, ±65 untuk kutipan serif.
- Huruf kapital hanya di awal kalimat. Tidak ada label ALL-CAPS.
- Jangan memberi warna atau gaya miring pada satu kata di judul sebagai hiasan. Gaya miring hanya milik kutipan PVMBG.

### 3.3 Bentuk, jarak, dan bayangan

| Token | Nilai | Dipakai untuk |
|---|---|---|
| `radius-xl` | 32px | Hero card, panel besar, tile gunung |
| `radius-l` | 20px | Kartu biasa, kartu kajian |
| `radius-m` | 12px | Input, kartu kutipan |
| `radius-pill` | 999px | Tombol, chip, badge |
| Jarak dasar | kelipatan 4 (4, 8, 12, 16, 24, 32, 48, 72, 120) | |
| Lebar isi | 1200px, margin samping 120px pada layar 1440 | |
| Bayangan `melayang` | `0 24px 48px -16px rgba(14,59,46,.35)` | **Hanya** untuk kartu yang melayang di atas ilustrasi/peta (seperti kartu pemutar Earth.fm) |

Kartu di permukaan datar memakai border `garis` 1px, **tanpa bayangan**. Radius dibedakan sesuai tingkat hierarki, bukan disamakan di semua tempat.

### 3.4 Ilustrasi

Gaya: **lanskap berlapis datar** seperti ilustrasi "to sleep / meditate / focus" di Earth.fm. Ada 3–5 lapisan bukit dan gunung dengan tekstur gouache halus, ditambah **garis kontur** tipis sebagai motif khas Lensa (mengingatkan pada peta topografi).

- Palet ilustrasi: `hutan`, `lumut`, `pakis`, `krem`, ditambah biru sungai `#4F8FB8` dan abu batu.
- Setiap gunung api yang ditampilkan punya **tile ilustrasi sendiri** dengan siluet yang berbeda (Semeru kerucut tinggi, Marapi melebar, dll.). Dipakai di kartu gunung, mirip kartu kategori Earth.fm.
- **Dilarang:** foto bencana, foto korban, gambar api/ledakan dramatis, logo PVMBG/Badan Geologi/ESDM.
- Motif garis kontur boleh dipakai sebagai pembatas seksi yang bergelombang (pengganti garis lurus).

### 3.5 Ikon

- Garis 1,75px, ujung membulat, ukuran 20/24px (misalnya Lucide atau Phosphor).
- Tombol bulat berisi panah (gaya Reboot Earth) dipakai **hanya** untuk satu aksi utama di hero.

### 3.6 Gerak

Satu momen besar saja, sisanya menjawab aksi pengguna:

1. **Saat halaman Beranda dibuka:** lapisan lanskap hero bergeser naik pelan dari belakang ke depan (stagger 80ms, durasi total ≤ 900ms), lalu kartu kutipan melayang masuk.
2. **Saat pengguna memilih versi rekomendasi:** latar sorotan kata yang berubah "tersapu" dari kiri ke kanan seperti stabilo (300ms). Ini menunjukkan apa yang berubah.
3. **Saat panel kajian dibuka:** panel meluncur dari kanan (250ms, ease-out).

Hormati `prefers-reduced-motion`: semua gerak diganti tampil langsung.
Jangan beri animasi muncul (fade-up) di setiap seksi dan jangan beri efek hover melompat di setiap kartu.

---

## 4. Suara dan tulisan

**Nada:** seperti petugas perpustakaan yang ramah. Tenang, jelas, membantu, tidak menakut-nakuti, tidak menggurui.

| Hindari | Pakai |
|---|---|
| "Fitur Jejak Rekomendasi" | "Apa yang berubah dari rekomendasi Semeru?" |
| "Submit" / "Proses" | "Cek titik ini", "Cetak Lembar Desa" |
| "Desa ini aman" | "Ini zona resmi di titik ini, dikutip dari peta PVMBG." |
| "Error 503" | "Kami belum bisa menghubungi MAGMA. Status disembunyikan supaya tidak ada informasi lama yang terlihat baru. Coba lagi dalam beberapa menit." |
| "Tidak ada data" | "Belum ada kajian PVMBG di sekitar titik ini. Kajian dibuat atas permintaan daerah, jadi ketiadaan kajian tidak berarti tidak ada bahaya." |
| "Real-time" | "Diperiksa otomatis 3 menit lalu" |

**Kata terlarang di teks buatan Lensa:** prediksi, aman, berbahaya, meningkat, berisiko, prioritas, real-time, nama level resmi di luar badge status. (Kutipan asli PVMBG dikecualikan.)

**Istilah teknis** (ZKGT, KRB, sektoral) selalu diberi penjelasan singkat lewat ikon "i" yang membuka kutipan Glosarium MAGMA.

---

## 5. Komponen

Setiap komponen di bawah ini wajib ada di Figma (halaman *Komponen*) dan di kode (`/components`).

### 5.1 Header
- Latar `hutan` di halaman Beranda (menyatu dengan hero), `kertas` di halaman lain.
- Kiri: logo garis kontur + "Lensa MAGMA" (Bricolage 800).
- Tengah: Gunung api · Gerakan tanah · Cara kerja · Untuk pengembang.
- Kanan: tombol pill `pakis` "Cek desa" (aksi paling sering dipakai).
- **Rel waktu** (gaya Reboot Earth): garis tipis vertikal di sisi kanan layar dengan teks kecil "Data diambil 01.40 WIB". Menempel di sisi kanan selama halaman digulir.

### 5.2 Kartu Kutipan PVMBG ⭐ (komponen terpenting)
```
┌──────────────────────────────────────────────┐
│▌ Teks asli PVMBG · Laporan 4 Des 2026, 18.00 │  ← small, lumut
│▌                                             │
│▌  "Masyarakat tidak melakukan aktivitas apa  │  ← Source Serif 4 Italic
│▌   pun di sektor tenggara di sepanjang       │
│▌   Besuk Kobokan, sejauh 17 km dari puncak." │
│▌                                             │
│▌  Baca laporan lengkap di MAGMA ↗            │  ← tautan
└──────────────────────────────────────────────┘
```
- Latar `kutipan`, garis kiri 4px `lumut`, radius 12px.
- Versi gelap (di atas `hutan`): latar `lumut`, teks `krem`.
- Varian **melayang** (di hero): kartu `kertas` dengan bayangan `melayang`, ditambah chip `pakis` "Berubah 4 Des" dan tombol bulat panah. Ini versi Lensa dari "kartu pemutar" Earth.fm.
- Atribut HTML: `data-verbatim="true"`. Isi tidak boleh dipotong, diringkas, atau diterjemahkan.

### 5.3 Label Informasi Turunan
- Pill kecil, latar `turunan-muda`, border 1px putus-putus `turunan`, teks "Informasi turunan Lensa, bukan informasi resmi PVMBG".
- Wajib menempel pada: ringkasan field, kategori tindakan, kasus serupa, ringkasan perubahan.

### 5.4 Badge Status
- Pill dengan titik putih + teks level, warna dari MAGMA.
- Di sampingnya selalu ada teks kecil "Status dari MAGMA · berlaku sejak …".
- Kalau data lebih tua dari 15 menit: badge diganti kotak `garis` bertuliskan "Status terkini tidak dapat diverifikasi. Lihat MAGMA."

### 5.5 Tile Gunung (gaya kartu Earth.fm)
```
┌───────────────────┐
│ [ilustrasi gunung]│  ← 4:3, radius-xl, ilustrasi lanskap berlapis
│                   │
│ ● Badge status    │  ← menempel di atas ilustrasi, kiri bawah
├───────────────────┤
│ Semeru            │  ← h3
│ Jawa Timur        │  ← small, batu
│ 3 perubahan       │  ← small, chip pakis bila berubah ≤ 30 hari
│ rekomendasi 2026  │
└───────────────────┘
```

### 5.6 Sorotan Perubahan (diff)
- Dua kolom: **Versi lama** | **Versi baru**, teks serif miring.
- Kata dihapus: latar `beda-hapus` + dicoret. Kata baru: latar `beda-tambah` + tebal.
- Di atasnya ada **kalimat ringkasan besar** (Bricolage 36px) beserta label turunan, misalnya: "Jarak larangan ke tenggara: 13 km → 17 km".
- Legenda kecil: "Oranye dicoret = dihapus · Biru tebal = baru".

### 5.7 Garis Waktu Versi
- Vertikal, titik bulat di garis `garis`; versi terpilih berupa titik `hutan` yang diisi lingkaran `pakis`.
- Setiap butir: tanggal (h3), "Versi 7, terbaru", satu kalimat apa yang berubah.
- Bisa dipilih dua versi untuk dibandingkan (default: terbaru vs sebelumnya).

### 5.8 Cek Titik
- Kartu berisi dua input (lintang, bujur) + teks "atau klik langsung di peta" + tombol "Cek titik ini".
- Hasil: Kartu Kutipan versi atribut zona ("Atribut peta resmi PVMBG") + kalimat "Bandingkan dengan teks rekomendasi di atas. Lensa tidak menyimpulkan aman atau tidak aman."
- Validasi ramah: "Lintang di Indonesia berkisar −11 sampai 6. Cek lagi angkanya."

### 5.9 Kartu Kajian
- Nomor bulat `hutan` (sama dengan penanda di peta), judul, "1,2 km dari titik ini · terbit 14 Mar 2025".
- Badge gelap "Kajian lahan relokasi" bila ada.
- Bisa dibuka (accordion) untuk menampilkan Kartu Kutipan rekomendasi asli + tautan MAGMA + "Lihat kasus serupa".

### 5.10 Tombol
| Varian | Tampilan | Dipakai untuk |
|---|---|---|
| Utama terang | pill `hutan`, teks `krem` | Aksi utama di permukaan terang |
| Utama gelap | pill `pakis`, teks `hutan` | Aksi utama di permukaan gelap |
| Kedua | pill transparan, border 1,5px | Aksi pendamping |
| Bulat panah | lingkaran 64px, border 1,5px `krem`, panah | Hanya satu, di hero |

Tinggi 48–52px, padding samping 24px, fokus keyboard: cincin 3px `pakis` + offset 2px.

### 5.11 Banner Data Beku
- Strip penuh di bawah header, latar `krem`, ikon jam.
- "Data per 13 Des 2026, 13.00 WIB. Akses API kompetisi telah berakhir, jadi data ini tidak diperbarui lagi. Cek MAGMA untuk informasi terkini."

### 5.12 Footer
- Latar `hutan`, ilustrasi garis kontur tipis di latar.
- Baris 1 (`krem`, tebal): "Sumber: MAGMA Indonesia, PVMBG."
- Baris 2: "Lensa MAGMA bukan kanal peringatan resmi PVMBG. Untuk status dan rekomendasi terkini, selalu cek magma.esdm.go.id."
- Tautan: Cara kerja · Feed & API · Kode sumber.

---

## 6. Tata letak halaman (desktop 1440)

### 6.1 Beranda
```
┌──────────────────────────────────────────────────────────────┬─┐
│ HEADER (latar hutan)                                         │ │
├──────────────────────────────────────────────────────────────┤r│
│                                                              │e│
│  Rekomendasi resmi,                    ┌──────────────────┐  │l│
│  mudah diikuti.          (display-xl,  │ ● Semeru         │  │ │
│                           krem)        │ "Masyarakat tidak│  │w│
│  Lensa merangkum rekomendasi gunung    │  melakukan..."   │  │a│
│  api dan kajian gerakan tanah dari     │ [Berubah 4 Des] →│  │k│
│  MAGMA, tanpa mengubah isinya.         └──────────────────┘  │t│
│                                        (kartu kutipan        │u│
│  (→)  Lihat apa yang berubah            melayang)            │ │
│                                                              │ │
│  ░░░▒▒▒▓▓▓ ilustrasi lanskap gunung berlapis + kontur ▓▓▓▒▒░  │ │
├──────────────────────────────────────────────────────────────┴─┤
│  (latar embun)                                                 │
│  Mau cek apa hari ini?                                (h2)     │
│  ┌──────────────────────────┐  ┌──────────────────────────┐    │
│  │ Rekomendasi gunung api   │  │ Kajian di sekitar desa   │    │
│  │ [pilih gunung ▾] [Lihat] │  │ [ketik nama desa] [Cari] │    │
│  └──────────────────────────┘  └──────────────────────────┘    │
│                                                                │
│  Gunung yang rekomendasinya berubah baru-baru ini       (h2)   │
│  [tile] [tile] [tile] [tile]   ← geser horizontal              │
│                                                                │
│  ～～～～ pembatas garis kontur ～～～～                          │
│  Dibuat untuk orang yang mengambil keputusan                   │
│  BPBD & pemda  |  Pengelola pendakian  |  Perangkat desa       │
│                                                                │
│  ┌ latar hutan ──────────────────────────────────────────┐     │
│  │ Lensa bukan kanal peringatan.  (display-l, krem)      │     │
│  │ Kami tidak menilai tempat aman atau tidak aman ...    │     │
│  └───────────────────────────────────────────────────────┘     │
├────────────────────────────────────────────────────────────────┤
│ FOOTER                                                         │
└────────────────────────────────────────────────────────────────┘
```
Rata kiri untuk semua teks. Hero setinggi ±760px.

### 6.2 Jejak Rekomendasi (per gunung)
```
HEADER
┌ pita gelap (hutan), tinggi ±360px, ilustrasi gunung di kanan ─────┐
│ Gunung api / Semeru                                               │
│ Gunung Semeru  (display-l, krem)   [● Badge status]               │
│ Status dari MAGMA, berlaku sejak …   [Lihat di MAGMA]             │
└───────────────────────────────────────────────────────────────────┘
(latar embun)
Yang diminta PVMBG saat ini                         (h2)
┌ Kartu Kutipan besar (quote-l) ────────┐ ┌ Ringkasan isi ────────┐
│                                       │ │ [label turunan]       │
│                                       │ │ Jarak · Arah · Sungai │
└───────────────────────────────────────┘ │ · Ditujukan untuk     │
                                          └───────────────────────┘
Apa yang berubah?                                   (h2)
"Jarak larangan ke tenggara: 13 km → 17 km"  [label turunan]
┌ Garis waktu ┐ ┌ Versi lama ─────────┐ ┌ Versi baru ─────────┐
│ ● 4 Des     │ │ serif + sorotan     │ │ serif + sorotan     │
│ ● 22 Nov    │ │                     │ │                     │
│ ○ 9 Okt     │ └─────────────────────┘ └─────────────────────┘
└─────────────┘
Apakah titik kami masuk zona rekomendasi resmi?     (h2)
┌ Peta ga_rek + legenda resmi (radius-xl) ──┐ ┌ Cek titik (melayang) ┐
│                                           │ │ lintang / bujur      │
│                                           │ │ [Cek titik ini]      │
└───────────────────────────────────────────┘ │ hasil atribut zona   │
                                              └──────────────────────┘
┌ pita pakis ─────────────────────────────────────────────────────┐
│ Pakai di SOP atau sistem Anda   [Cetak Lembar Perubahan] [Feed] │
└─────────────────────────────────────────────────────────────────┘
FOOTER
```

### 6.3 Peta Kajian Garut
```
HEADER (kertas)
┌──────────────────────────────────────┬──────────────────────────┐
│ PETA (sticky, setinggi layar)        │ PANEL (kertas, gulir)    │
│ ┌ Lapisan peta resmi ┐   [Tabel]     │ [Cari desa…………………] │
│ │ ◉ ZKGT             │               │                          │
│ │ ◉ Prakiraan Des    │               │ Desa Cibodas (display-l) │
│ │ ◉ Lokasi kajian    │               │ Kec. Cikajang · kode …   │
│ └────────────────────┘               │                          │
│        ⓸      ⓵                      │ Zona resmi di titik ini  │
│     ( radius 5 km  ◎  )              │ [kutipan ZKGT]           │
│        ⓶        ⓷                    │ [kutipan prakiraan]      │
│                                      │                          │
│ ┌ Legenda resmi ┐                    │ 5 kajian dalam 5 km      │
│ └───────────────┘                    │ (5 km) (10 km)           │
│                                      │ [kartu kajian 1, terbuka]│
│                                      │ [kartu kajian 2…5]       │
│                                      │ ～ kontur ～              │
│                                      │ Kasus serupa [turunan]   │
│                                      │ Tindakan terbanyak       │
│                                      │ ┌ pita hutan ──────────┐ │
│                                      │ │ Bawa ke musyawarah   │ │
│                                      │ │ [Cetak Lembar Desa]  │ │
│                                      │ └──────────────────────┘ │
└──────────────────────────────────────┴──────────────────────────┘
```
Lebar peta 60%, panel 40% (min 520px). Kontrol di atas peta memakai kartu `kertas` dengan bayangan `melayang`.

### 6.4 Metode & Evaluasi
- Pita gelap pendek berisi judul "Cara Lensa bekerja".
- Diagram alur sederhana: MAGMA → Lensa → BPBD / pengelola / desa, digambar dengan garis kontur.
- Angka evaluasi tampil sebagai **hitungan** ("38 dari 41 versi terbaca benar"), bukan persen dari sampel kecil.
- Seksi "Apa yang sengaja tidak kami lakukan" memakai daftar dengan ikon garis.

### 6.5 Lembar Desa dan Lembar Perubahan (cetak)
Lembar cetak **sengaja polos**: hitam-putih, tanpa ilustrasi, tanpa latar gelap, supaya tetap jelas setelah difotokopi.
- A4, margin 15mm, isi minimal 11pt.
- Wajib: judul, kotak "Dicetak [tanggal]" bergaris tebal, QR ke versi terkini, sumber, disclaimer.
- Sorotan perubahan di cetakan: dicoret (dihapus) vs tebal bergaris bawah (baru).
- Satu-satunya jejak merek: logo garis kontur kecil di footer.

---

## 7. Responsif (prioritas desktop)

Desktop adalah prioritas demo. Aturan minimal supaya tidak rusak di HP:
- Di bawah 768px, peta Garut tampil di atas dan panel berubah menjadi **bottom sheet** yang bisa ditarik.
- Diff dua kolom menjadi tab "Versi lama | Versi baru".
- `display-xl` turun menjadi 48px, margin samping 20px.

---

## 8. Aksesibilitas

- Kontras teks minimal 4,5:1 (semua kombinasi di 3.1 sudah memenuhi).
- Arti tidak boleh hanya disampaikan lewat warna: diff memakai coret/tebal, status memakai teks.
- Fokus keyboard selalu terlihat (cincin `pakis`).
- Semua isi peta punya **tabel pengganti**.
- Heading berurutan (satu `h1` per halaman).
- Target klik minimal 44×44px.
- Ilustrasi bersifat dekoratif (`alt=""`), kecuali peta.

---

## 9. Token untuk kode (Tailwind)

```js
// tailwind.config.js (bagian theme.extend)
colors: {
  hutan: '#0E3B2E',
  lumut: '#1F5A44',
  pakis: '#D8EE6A',
  embun: '#F2F5EE',
  kertas: '#FFFFFF',
  krem: '#F4EFDC',
  batu: '#5E6B63',
  garis: '#D5DDD3',
  kutipan: '#E9F0E4',
  turunan: { DEFAULT: '#6B4E8C', muda: '#F1ECF6' },
  beda: { hapus: '#F7DFC0', tambah: '#D3E6F5' },
  tautan: '#1D4F7A',
},
fontFamily: {
  display: ['"Bricolage Grotesque"', 'system-ui', 'sans-serif'],
  sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
  resmi: ['"Source Serif 4"', 'Georgia', 'serif'],
},
borderRadius: { m: '12px', l: '20px', xl: '32px' },
boxShadow: { melayang: '0 24px 48px -16px rgba(14,59,46,.35)' },
maxWidth: { isi: '1200px' },
```

```css
/* Kutipan resmi: satu kelas, dipakai di semua tempat */
.kutipan-resmi {
  @apply bg-kutipan border-l-4 border-lumut rounded-m px-6 py-5;
}
.kutipan-resmi blockquote {
  @apply font-resmi italic text-lg leading-[1.65] text-hutan;
}
```

Ketiga font tersedia gratis di Google Fonts (lisensi OFL). Cantumkan di daftar komponen.

---

## 10. Checklist sebelum desain dianggap selesai

- [ ] Semua teks asli PVMBG memakai Kartu Kutipan + `data-verbatim`.
- [ ] Semua informasi turunan memakai Label Turunan.
- [ ] Warna status hanya muncul di Badge Status dan legenda resmi.
- [ ] Tidak ada kata terlarang di teks buatan Lensa.
- [ ] Setiap layar punya sumber, waktu terbit, dan disclaimer.
- [ ] Banner data beku dan keadaan "status tidak dapat diverifikasi" sudah didesain.
- [ ] Keadaan kosong (belum ada kajian) sudah didesain dengan kalimat jujur.
- [ ] Lembar cetak muat 1 halaman A4 dan terbaca setelah dicetak hitam-putih.
- [ ] Fokus keyboard terlihat di semua elemen interaktif.
- [ ] Tidak ada logo PVMBG/Badan Geologi/ESDM.
- [ ] Data di mockup diberi tanda "data contoh"; di aplikasi semua data diambil dari API Lensa.
