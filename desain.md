# Lensa MAGMA — Panduan Desain (desain.md)

Versi 2.0 · 13 Desember 2026 · Menggantikan versi 1.0
Pemegang: D2 (UI/UX) · Pelaksana: D1 (Frontend)

> Versi ini mengikuti referensi **AHEAD** (landing page perjalanan): menu bar pill yang melayang, seksi berupa **panel besar bersudut bulat**, kartu bergambar dengan **tombol panah bulat**, judul tebal dengan satu frasa berwarna, dan label kecil di atas judul.
> Aturan proyek Lensa tetap berlaku: kutipan PVMBG tidak diubah, tidak ada kesimpulan "aman/berbahaya", dan setiap layar punya sumber serta disclaimer.

---

## 1. Rasa yang dituju

**Lembut, rapi, mengundang.** Latar putih hangat, panel-panel membulat yang tampak "mengambang" dengan bayangan halus, ilustrasi 3D yang ramah, dan satu warna aksen yang tegas untuk tombol. Pengguna awam harus merasa sedang membuka aplikasi modern yang mudah, bukan dokumen pemerintah.

### Yang diambil dari AHEAD → padanannya di Lensa

| AHEAD | Lensa MAGMA |
|---|---|
| Menu bar pill di tengah + logo pill + tombol cari bulat + CTA pill | Sama persis strukturnya (lihat 5.1) |
| Hero: judul 2 baris, frasa terakhir berwarna, 2 tombol, 3 poin kepercayaan | Sama. Frasa berwarna: "Mudah Diikuti." |
| Jendela pesawat berisi pemandangan | **Jendela lensa bundar** berisi ilustrasi gunung + garis kontur. "Lensa" secara harfiah |
| Kartu kaca "Next Stop" | Kartu kaca "Perubahan terbaru: Semeru, 4 Des" |
| "Where Will You Go Next?" + 5 kartu destinasi | "Gunung Mana yang Mau Dicek?" + 5 kartu gunung api |
| "Travel Your Way." + 4 kartu ikon 3D | "Pilih Kebutuhan Anda." + 4 kartu fitur ikon 3D |
| Featured journey + harga | Sorotan perubahan rekomendasi + kutipan PVMBG |
| "Why AHEAD?" 4 chip | "Kenapa Lensa?" 4 chip |
| Testimoni | Suara pengguna (**hanya kutipan asli berizin**) |
| Newsletter | Feed perubahan untuk sistem lain (ditarik, bukan dikirim) |
| Banner CTA bergambar | Banner "Bawa ke musyawarah desa" + kartu kaca Lembar Desa |

### Satu perubahan penting: aksen **hijau**, bukan oranye

Oranye di AHEAD **tidak dipakai**, karena oranye adalah warna status **Siaga (Level III)** di MAGMA. Kalau tombol dan judul berwarna oranye, pengguna bisa salah mengira ada peringatan. Strukturnya tetap sama, tapi warna aksennya diganti **hijau lensa** dengan gradasi yang setara.

---

## 2. Token warna

| Token | Hex | Peran |
|---|---|---|
| `pasir` | `#F5F3EF` | Latar halaman (putih hangat seperti AHEAD) |
| `panel` | `#FAF9F6` | Latar panel seksi besar |
| `kartu` | `#FFFFFF` | Kartu di dalam panel |
| `tinta` | `#15201C` | Judul dan teks utama (hampir hitam, sedikit hijau) |
| `tinta-2` | `#5F6B66` | Teks kedua, deskripsi kartu |
| `garis` | `#ECE8E1` | Border halus, pemisah |
| `hijau` | `#1F8A5B` | **Aksen utama**: frasa berwarna di judul, label kecil, ikon aktif, tautan |
| `hijau-tua` | `#13573A` | Hover, teks di atas latar hijau muda |
| `hijau-muda` | `#E4F3EA` | Latar ikon bulat, chip |
| `cta` | gradasi `#2BA36C → #167048` (135°) | Tombol utama (pengganti gradasi oranye AHEAD) |
| `pakis` | `#D8EE6A` | Chip kecil "Berubah" di kartu. Tidak pernah sebagai titik tanpa teks |
| `kutipan` | `#EEF4EF` | Latar kartu kutipan PVMBG |
| `turunan` / `turunan-muda` | `#6B4E8C` / `#F1ECF6` | Label "Informasi turunan Lensa" |
| `beda-hapus` / `beda-tambah` | `#F7DFC0` / `#D3E6F5` | Sorotan kata dihapus / baru |

**Warna status MAGMA** (Normal, Waspada, Siaga, Awas) hanya untuk `BadgeStatus` dan legenda resmi. **Warna layer peta** selalu mengikuti legenda resmi PVMBG.

---

## 3. Gaya teks

Dua keluarga huruf saja, seperti AHEAD, ditambah serif khusus untuk teks resmi.

| Peran | Huruf |
|---|---|
| Semua teks Lensa (judul, isi, tombol, menu) | **Plus Jakarta Sans** — 800 untuk judul, 700 untuk judul kartu, 600 untuk tombol/menu, 400–500 untuk isi |
| Teks asli PVMBG | **Source Serif 4 Italic** (kutipan) dan Regular (atribut zona) |

### Skala teks (desktop 1440)

| Token | Ukuran / tinggi baris / tracking | Berat | Contoh di AHEAD | Contoh di Lensa |
|---|---|---|---|---|
| `eyebrow` | 12 / 16 / **+14%**, HURUF KAPITAL | 700, warna `hijau` | "POPULAR DESTINATIONS" | "GUNUNG API DIPANTAU" |
| `hero` | 64 / 68 / −3% | 800, `tinta` | "Go Somewhere Worth Remembering." | "Rekomendasi Resmi, Mudah Diikuti." |
| `section` | 40 / 46 / −2% | 800, `tinta` | "Where Will You Go Next?" | "Gunung Mana yang Mau Dicek?" |
| `panel-title` | 28 / 34 / −1% | 800 | "Travel Without the Headache." | "Resmi Tanpa Diubah." |
| `card-title` | 17 / 24 | 700 | "Switzerland" | "Semeru" |
| `lead` | 19 / 30 | 400, `tinta-2` | Subjudul hero | Subjudul hero |
| `body` | 15 / 24 | 400, `tinta-2` | Deskripsi kartu | Deskripsi kartu |
| `small` | 13 / 20 | 500, `tinta-2` | "Curated destinations" | "Dikutip apa adanya" |
| `button` | 15 / 20 | 600 | "Explore Journeys" | "Lihat Perubahan" |
| `nav` | 14 / 20 | 600 | "Destinations" | "Gunung Api" |
| `quote` | 17 / 28 | Source Serif 4 Italic | — | Kutipan PVMBG di kartu |

### Aturan judul

- Judul seksi memakai **Title Case** dan diakhiri titik atau tanda tanya, seperti AHEAD ("Pilih Kebutuhan Anda.").
- **Frasa berwarna:** di setiap halaman, hanya judul hero yang memakai frasa berwarna `hijau` (akhir kalimat). Judul seksi lain tetap `tinta` supaya tekanannya tidak hilang.
- Eyebrow selalu satu baris, maksimal 5 kata, langsung di atas judul seksi.
- Teks isi rata kiri, maksimal ±70 karakter per baris.

---

## 4. Bentuk, bayangan, dan kaca

| Token | Nilai | Dipakai untuk |
|---|---|---|
| `radius-panel` | 32px | Panel seksi besar, banner CTA, jendela hero |
| `radius-kartu` | 20px | Kartu gunung, kartu fitur, kartu testimoni |
| `radius-gambar` | 16px | Gambar di dalam kartu |
| `radius-pill` | 999px | Menu bar, logo, tombol, chip, input |
| `shadow-lembut` | `0 1px 0 rgba(255,255,255,.9) inset, 0 2px 6px rgba(40,30,20,.04), 0 16px 40px -16px rgba(40,30,20,.14)` | Panel dan kartu |
| `shadow-cta` | `0 10px 24px -8px rgba(23,112,72,.45)` | Tombol utama |
| `kaca` | latar `rgba(255,255,255,.72)`, `backdrop-blur: 16px`, border 1px `rgba(255,255,255,.9)` | Menu bar, kartu melayang di hero dan banner |

Jarak: kelipatan 4. Lebar isi 1240px (margin 100px di 1440). Jarak antarpanel 20px (panel saling berdekatan seperti AHEAD). Padding dalam panel 36–40px.

**Ilustrasi:** gaya **3D clay** yang lembut, seperti ikon ransel/torii di AHEAD. Contoh objek: gunung kecil, peta lipat, kaca pembesar, kertas cetak, pin lokasi, buku. Kartu gunung memakai **ilustrasi lanskap** per gunung (bukan foto). **Dilarang:** foto bencana, foto korban, logo PVMBG/Badan Geologi/ESDM.

---

## 5. Komponen

### 5.1 Menu bar (header)
```
 ╭──────────────╮   ╭────────────────────────────────────────────────────╮   ╭───╮  ╭────────────────────╮
 │ ◎ LENSA MAGMA │   │ Gunung Api  Gerakan Tanah  Lembar Cetak  Cara Kerja │   │ ⌕ │  │ Cek Desa Saya  →  │
 ╰──────────────╯   ╰────────────────────────────────────────────────────╯   ╰───╯  ╰────────────────────╯
   logo pill (kaca)          menu pill di tengah (kaca)                        cari     CTA gradasi hijau
```
- Tinggi 52px, posisi `sticky` 16px dari atas, semua elemen gaya **kaca**.
- Logo: ikon lensa + "LENSA MAGMA", huruf 800, tracking +4%.
- Menu aktif: latar `kartu`, teks `hijau-tua`, ada bayangan kecil di dalam pill.
- Tombol cari 52×52 bulat, membuka pencarian gunung/desa.
- CTA: "Cek Desa Saya" + panah dalam lingkaran putih kecil.

### 5.2 Tombol
| Varian | Tampilan |
|---|---|
| **Utama** | pill gradasi `cta`, teks putih 600, panah `→` di kanan, `shadow-cta`, tinggi 52 |
| **Kedua** | pill `kartu`, teks `tinta` 600, `shadow-lembut`, tinggi 52 |
| **Panah bulat** | lingkaran 36px, latar `hijau-muda`, panah `hijau` → dipakai di pojok kanan bawah kartu |
| **Lihat semua** | pill kecil (tinggi 36) `kartu`, teks 13/600 + panah hijau → di kanan atas panel |

Fokus keyboard: cincin 3px `hijau` + offset 2px.

### 5.3 Panel seksi
```
╭────────────────────────────────────────────────────────────────╮
│ EYEBROW HIJAU                                                  │
│ Judul Seksi.                                 ( Lihat semua → ) │
│                                                                │
│  [kartu] [kartu] [kartu] [kartu] [kartu]                       │
╰────────────────────────────────────────────────────────────────╯
```
Latar `panel`, `radius-panel`, `shadow-lembut`, border 1px putih.

### 5.4 Kartu gunung (padanan kartu destinasi)
```
╭───────────────────╮
│ ╭───────────────╮ │
│ │  ilustrasi    │ │   gambar 4:3, radius 16
│ │  gunung       │ │
│ │ [● Status]    │ │   badge status MAGMA, kiri bawah gambar
│ ╰───────────────╯ │
│ Semeru            │   card-title
│ Jawa Timur.       │   body, 2 baris maks
│ [Berubah 4 Des] ( → )   chip pakis bila berubah ≤ 30 hari · panah bulat
╰───────────────────╯
```
Lebar ±224px, 5 kartu per baris. Hover: bayangan sedikit lebih dalam, tanpa lompatan.

### 5.5 Kartu fitur (padanan "Travel Your Way")
Kartu horizontal: ilustrasi 3D 72px di kiri, judul + deskripsi singkat di tengah, panah bulat di kanan bawah.

### 5.6 Kartu kutipan PVMBG
- Latar `kutipan`, garis kiri 4px `hijau`, radius 16.
- Label kecil di atas: "Teks asli PVMBG · Laporan 4 Des 2026".
- Isi: `quote` (serif miring). Atribut `data-verbatim="true"`. Isi tidak boleh dipotong atau diringkas.

### 5.7 Label informasi turunan
Pill kecil `turunan-muda`, border putus-putus `turunan`: "Informasi turunan Lensa, bukan informasi resmi PVMBG". Wajib pada ringkasan field, kategori, kasus serupa, dan ringkasan perubahan.

### 5.8 Chip poin
Pill `kartu` + ikon bulat `hijau-muda` + teks 14/600. Dipakai di "Kenapa Lensa?" dan baris kepercayaan hero.

### 5.9 Kartu kaca melayang
Gaya `kaca`, radius 24, ikon bulat hijau di kiri atas, teks kecil + teks tebal 2 baris, panah. Contoh: "Perubahan terbaru / Semeru, 4 Des →".

### 5.10 Footer
Satu baris seperti AHEAD (logo + tagline, menu, ikon), **ditambah** baris atribusi wajib:
- "Sumber: MAGMA Indonesia, PVMBG. Waktu terbit tertera di setiap informasi."
- "Lensa MAGMA bukan kanal peringatan resmi PVMBG. Untuk status dan rekomendasi terkini, selalu cek magma.esdm.go.id."

### 5.11 Banner data beku
Pill lebar di bawah menu bar, latar `#FFF4D6`: "Data per [tanggal, jam] WIB. Akses API kompetisi telah berakhir. Cek MAGMA untuk informasi terkini."

---

## 6. Landing page (Beranda) — tata letak lengkap

```
 ( ◎ LENSA MAGMA )   ( Gunung Api  Gerakan Tanah  Lembar Cetak  Cara Kerja )   (⌕) ( Cek Desa Saya → )

 REKOMENDASI RESMI PVMBG, LEBIH MUDAH DIPAKAI                ╭───────────────╮
 Rekomendasi Resmi,                                          │  ╭─────────╮  │  ╭───────────────╮
 Mudah Diikuti.        ← "Mudah Diikuti." warna hijau        │  │ilustrasi│  │  │ ✈ Perubahan   │
                                                             │  │ gunung  │  │  │   terbaru     │
 Lensa merangkum rekomendasi gunung api dan kajian           │  │+kontur  │  │  │ Semeru,       │
 gerakan tanah dari MAGMA Indonesia, tanpa mengubah          │  ╰─────────╯  │  │ 4 Des      →  │
 isinya. Lihat apa yang berubah, dan apa yang berlaku        ╰───────────────╯  ╰───────────────╯
 di sekitar desa Anda.                                        jendela lensa       kartu kaca
                                                              (lingkaran 420px)   melayang
 ( Lihat Perubahan → )  ( Cek Desa Saya )

 (✓) Dikutip apa adanya  (⏱) Ada sumber & waktu terbit  (⎙) Bisa dicetak untuk desa

╭────────────────────────────────────────────────────────────────────────────────────╮
│ GUNUNG API DIPANTAU                                                                │
│ Gunung Mana yang Mau Dicek?                                ( Lihat semua gunung → )│
│ [Semeru] [Lewotobi] [Ibu] [Marapi] [Merapi]   ← 5 kartu gunung (5.4)               │
╰────────────────────────────────────────────────────────────────────────────────────╯
╭────────────────────────────────────────────────────────────────────────────────────╮
│ CARA MEMAKAI LENSA                        Dari memeriksa SOP pendakian sampai      │
│ Pilih Kebutuhan Anda.                     menyiapkan relokasi warga, mulai di sini.│
│ [🎒 Lacak perubahan] [📍 Cek titik] [🗺 Kajian sekitar desa] [🖨 Lembar cetak]      │
╰────────────────────────────────────────────────────────────────────────────────────╯
╭──────────────────────────────────────────────────╮ ╭───────────────────────────────╮
│ SOROTAN PERUBAHAN                                │ │ KENAPA LENSA?                 │
│ ╭────────────╮  Semeru: Jarak Larangan Berubah   │ │ Resmi Tanpa Diubah.           │
│ │ ilustrasi  │  ▣ Versi 7 · 4 Des 2026           │ │ (Kutipan asli) (Ada sumber)   │
│ │ Semeru     │  ◎ Besuk Kobokan                  │ │ (Bisa dicetak) (Feed terbuka) │
│ ╰────────────╯  ▌"…sejauh 17 km dari puncak…"    │ ╰───────────────────────────────╯
│                 13 km → 17 km [turunan]  ( Lihat Perbandingan → )                   │
╰──────────────────────────────────────────────────╯
╭──────────────────────────────────────────────────╮ ╭───────────────────────────────╮
│ SUARA PENGGUNA                                   │ │ (ilustrasi lanskap, gelap)    │
│ Dipakai oleh Orang di Lapangan.                  │ │ Sambungkan Sistem Anda.       │
│ [kutipan 1] [kutipan 2] [kutipan 3]              │ │ Feed perubahan rekomendasi    │
│  ← hanya kutipan asli berizin, lihat 6.6         │ │ ( /feed/perubahan…atom  ⧉ )   │
╰──────────────────────────────────────────────────╯ ╰───────────────────────────────╯
╭────────────────────────────────────────────────────────────────────────────────────╮
│ (latar ilustrasi lanskap gunung + desa, lebar penuh)                               │
│ BAWA KE MUSYAWARAH DESA                                      ╭──────────────────╮  │
│ Siap Membawa Informasi Resmi ke Desa?                        │ ⎙ Lembar Desa    │  │
│ Satu halaman A4 berbahasa sederhana untuk balai desa.        │   Satu halaman A4│  │
│ ( Cetak Lembar Desa → )                                      ╰──────────────────╯  │
╰────────────────────────────────────────────────────────────────────────────────────╯
 ◎ LENSA MAGMA  Rekomendasi resmi, mudah diikuti.     Gunung Api · Gerakan Tanah · Cara Kerja · API   (GitHub)(Feed)
 Sumber: MAGMA Indonesia, PVMBG. · Lensa MAGMA bukan kanal peringatan resmi PVMBG. Cek magma.esdm.go.id.
```

### 6.1 Hero
- Tinggi ±640px, latar `pasir` dengan cahaya lembut di belakang jendela lensa (radial `#FFFFFF` → transparan).
- **Jendela lensa:** lingkaran 420px dengan bingkai tebal putih (24px, `shadow-lembut`) dan pantulan cahaya di sisi kiri atas. Di dalamnya ilustrasi lanskap Semeru berlapis dengan garis kontur tipis. Ini gambar paling ikonik di halaman.
- **Kartu kaca** menempel di kanan atas jendela, sedikit tumpang-tindih dengan bingkainya.
- Teks kartu kaca diambil dari API (perubahan rekomendasi terbaru), tidak diketik manual.

### 6.2 Gunung Mana yang Mau Dicek?
- 5 kartu gunung. Urutan: gunung dengan perubahan rekomendasi terbaru lebih dulu. Semeru selalu ada.
- Badge status dan tanggal diambil dari API. Kalau status tidak bisa diverifikasi, badge diganti "Status tidak dapat diverifikasi".

### 6.3 Pilih Kebutuhan Anda.
| Ilustrasi 3D | Judul | Deskripsi | Tujuan |
|---|---|---|---|
| Kaca pembesar di atas kertas | Lacak Perubahan | Lihat versi lama dan baru rekomendasi gunung api. | Jejak Rekomendasi |
| Pin di atas peta lipat | Cek Titik | Apakah basecamp atau pos Anda masuk zona resmi? | Cek titik |
| Rumah kecil di lereng | Kajian Sekitar Desa | Semua kajian PVMBG di dekat desa Anda. | Peta Kajian Garut |
| Printer dengan kertas | Lembar Cetak | Satu halaman A4 untuk rapat dan balai desa. | Lembar Desa / Perubahan |

### 6.4 Sorotan Perubahan
- Kartu besar: ilustrasi gunung (kiri, 280×200, radius 16), lalu judul, 2 baris meta dengan ikon (versi + tanggal, nama sungai), kartu kutipan PVMBG pendek, ringkasan "13 km → 17 km" + label turunan, dan tombol utama "Lihat Perbandingan →".
- Posisi ini menggantikan "harga" di AHEAD. Angka perubahannya menjadi pusat perhatian.

### 6.5 Kenapa Lensa? → "Resmi Tanpa Diubah."
4 chip (5.8): Kutipan asli PVMBG · Selalu ada sumber & waktu · Bisa dicetak · Feed terbuka untuk sistem lain.

### 6.6 Suara Pengguna
- **Hanya kutipan asli** dari pengguna sasaran (BPBD, pengelola pendakian, perangkat desa, relawan) yang sudah memberi izin. Tampilkan nama/peran sesuai izin.
- Foto profil diganti ilustrasi inisial, kecuali ada izin foto.
- **Kalau belum ada kutipan asli, seksi ini tidak ditampilkan.** Jangan pernah memakai testimoni karangan. Panel "Sambungkan Sistem Anda" lalu melebar ke seluruh baris.

### 6.7 Sambungkan Sistem Anda (padanan newsletter)
- Kartu gelap dengan ilustrasi lanskap di bagian atas.
- Input pill berisi alamat feed + tombol salin bulat hijau.
- Teks kecil: "Feed ini dibaca oleh sistem Anda. Lensa tidak mengirim notifikasi."

### 6.8 Banner penutup
- Panel lebar penuh, `radius-panel`, latar ilustrasi lanskap desa di kaki gunung (bukan foto), dengan gradasi gelap di kiri supaya teks putih terbaca.
- Eyebrow, judul putih 40px, subjudul, tombol utama, dan kartu kaca "Lembar Desa / Satu halaman A4" di kanan.

---

## 7. Halaman lain memakai sistem yang sama

| Halaman | Penerapan gaya |
|---|---|
| **Jejak Rekomendasi** | Hero kecil: eyebrow "GUNUNG API · JAWA TIMUR", judul "Gunung Semeru", badge status, jendela lensa kecil (240px). Lalu panel "Yang Diminta PVMBG Saat Ini.", panel "Apa yang Berubah?" (garis waktu + dua kolom diff), panel "Apakah Titik Kami Masuk Zona Resmi?" (peta + kartu Cek titik). |
| **Peta Kajian Garut** | Menu bar tetap melayang di atas peta. Peta penuh di kiri, panel kanan berupa kartu besar `radius-panel` dengan bagian-bagian yang dipisah kartu kecil. Kontrol layer dan legenda memakai gaya kaca. |
| **Metode & Evaluasi** | Panel-panel dengan angka hitungan besar ("38 dari 41 versi terbaca benar"). |
| **Lembar Desa / Perubahan (cetak)** | **Tidak** memakai gaya ini. Tetap polos hitam-putih supaya jelas setelah difotokopi. |

---

## 8. Suara dan tulisan

- Nada ramah, singkat, aktif. Tombol menyebut hasilnya: "Cek Titik Ini", "Cetak Lembar Desa".
- **Kata terlarang di teks buatan Lensa:** prediksi, aman, berbahaya, meningkat, berisiko, prioritas, real-time, nama level di luar badge status.
- Keadaan kosong: "Belum ada kajian PVMBG di sekitar titik ini. Kajian dibuat atas permintaan daerah, jadi ketiadaan kajian tidak berarti tidak ada bahaya."
- Gagal memuat status: "Kami belum bisa memastikan status terbaru. Status disembunyikan supaya tidak ada informasi lama yang tampak baru. Lihat MAGMA."

---

## 9. Kode (Tailwind + CSS)

```js
// tailwind.config.js → theme.extend
colors: {
  pasir: '#F5F3EF', panel: '#FAF9F6', kartu: '#FFFFFF',
  tinta: { DEFAULT: '#15201C', 2: '#5F6B66' },
  garis: '#ECE8E1',
  hijau: { DEFAULT: '#1F8A5B', tua: '#13573A', muda: '#E4F3EA' },
  pakis: '#D8EE6A',
  kutipan: '#EEF4EF',
  turunan: { DEFAULT: '#6B4E8C', muda: '#F1ECF6' },
  beda: { hapus: '#F7DFC0', tambah: '#D3E6F5' },
},
fontFamily: {
  sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
  resmi: ['"Source Serif 4"', 'Georgia', 'serif'],
},
fontSize: {
  eyebrow: ['12px', { lineHeight: '16px', letterSpacing: '0.14em', fontWeight: '700' }],
  hero: ['64px', { lineHeight: '68px', letterSpacing: '-0.03em', fontWeight: '800' }],
  section: ['40px', { lineHeight: '46px', letterSpacing: '-0.02em', fontWeight: '800' }],
  'panel-title': ['28px', { lineHeight: '34px', letterSpacing: '-0.01em', fontWeight: '800' }],
},
borderRadius: { panel: '32px', kartu: '20px', gambar: '16px' },
boxShadow: {
  lembut: 'inset 0 1px 0 rgba(255,255,255,.9), 0 2px 6px rgba(40,30,20,.04), 0 16px 40px -16px rgba(40,30,20,.14)',
  cta: '0 10px 24px -8px rgba(23,112,72,.45)',
},
maxWidth: { isi: '1240px' },
```

```css
.kaca { @apply bg-white/70 backdrop-blur-xl border border-white/90 shadow-lembut; }
.panel { @apply bg-panel rounded-panel shadow-lembut border border-white p-10; }
.btn-utama {
  @apply inline-flex items-center gap-3 h-[52px] px-6 rounded-full text-white font-semibold shadow-cta;
  background: linear-gradient(135deg, #2BA36C, #167048);
}
.btn-kedua { @apply inline-flex items-center gap-3 h-[52px] px-6 rounded-full bg-kartu text-tinta font-semibold shadow-lembut; }
.btn-panah { @apply grid place-items-center w-9 h-9 rounded-full bg-hijau-muda text-hijau; }
.eyebrow { @apply text-eyebrow uppercase text-hijau; }
.kutipan-resmi { @apply bg-kutipan border-l-4 border-hijau rounded-gambar px-5 py-4; }
.kutipan-resmi blockquote { @apply font-resmi italic text-[17px] leading-7 text-tinta; }
```

Kedua font gratis di Google Fonts (OFL). Ilustrasi 3D bisa dibuat dengan generator gambar lalu dirapikan, atau memakai paket ikon 3D berlisensi jelas. Catat sumber dan lisensinya di daftar komponen.

---

## 10. Checklist

- [ ] Menu bar, panel, kartu, dan tombol sesuai komponen di bagian 5.
- [ ] Tidak ada oranye kecuali di badge status Siaga dan legenda resmi.
- [ ] Hanya judul hero yang memakai frasa berwarna.
- [ ] Semua teks PVMBG memakai kartu kutipan + `data-verbatim`.
- [ ] Semua informasi turunan memakai label turunan.
- [ ] Status, tanggal, dan angka di landing diambil dari API, bukan diketik manual.
- [ ] Seksi Suara Pengguna hanya muncul bila ada kutipan asli berizin.
- [ ] Footer memuat sumber dan disclaimer.
- [ ] Banner data beku sudah didesain.
- [ ] Kontras teks ≥ 4,5:1 (teks putih di atas gradasi hijau sudah memenuhi), fokus keyboard terlihat, target klik ≥ 44px.
- [ ] Tidak ada logo PVMBG/Badan Geologi/ESDM, tidak ada foto bencana.
