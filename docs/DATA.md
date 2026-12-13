# Sumber Data & Lisensi

| Sumber | Dipakai untuk | Lisensi / atribusi | Catatan |
|---|---|---|---|
| **MAGMA Indonesia, PVMBG** (`vsi.esdm.go.id/data`) | Status, VAR, gerakan tanah, gempa-tsunami, wilayah, dasbor, CAP | Data resmi PVMBG; sumber ditampilkan di setiap layar | Komponen utama |
| **MAGMA WMS publik** (`pmbgi:*`) | Zona rekomendasi, KRB, ZKGT, prakiraan gerakan tanah | MAGMA Indonesia, PVMBG | Ditampilkan apa adanya, cache harian |
| **Kemendagri (gazetir desa)** | Pencarian desa | Perlu verifikasi lisensi; **tidak dibundel** | Impor via `scripts/import_desa.py` |
| **OpenStreetMap** | Fasilitas penting, titik kumpul, peta dasar | © OpenStreetMap contributors — **ODbL** | Disimpan terpisah (`backend/data/osm/`), label "mungkin tidak lengkap" |
| **Foto pengamatan PVMBG** (laporan VAR) | Foto di halaman gunung, laporan, peta | MAGMA Indonesia, PVMBG; tanggal laporan ditampilkan | Lewat proxy `/api/foto-pengamatan/*`, disimpan di `backend/data/foto_pengamatan/`; browser tidak memanggil server ESDM |
| **Wikimedia Commons** | Foto ilustrasi lanskap gunung (kartu, kepala halaman) | Per berkas: CC0, domain publik, CC BY 2.0, CC BY-SA 3.0/4.0 (tabel di bawah) | Disimpan lokal di `frontend/public/foto/gunung/`, diperkecil (maks 900 px); label "foto ilustrasi, bukan kondisi terkini" |

## Kredit foto ilustrasi (Wikimedia Commons)
Foto diambil dari gambar utama artikel Wikipedia tiap gunung, dicek lisensinya di Commons, lalu diperkecil.
Perubahan: hanya ukuran (dan titik potong tampilan lewat CSS). Ili Lewotolok tidak punya gambar di artikel Wikipedia, jadi fotonya dicari langsung di Commons.
Foto BRO (panorama Bromo) dan MAR (Marapi dari sawah) juga dipakai untuk banner beranda.
Daftar yang sama tampil di aplikasi: halaman Cara Kerja → Kredit foto.

| Kode | Pembuat (berkas sumber) | Lisensi |
|---|---|---|
| AWU | [Kristianto (VSI)](https://commons.wikimedia.org/wiki/File:Mount_Awu_Crater.jpg) | Domain publik |
| BAN | [Tom Casadevall, USGS](https://commons.wikimedia.org/wiki/File:Banda_Api.jpg) | Domain publik |
| BRO | [Riza Nugraha](https://commons.wikimedia.org/wiki/File:Bromo-Semeru-Batok-Widodaren.jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) |
| DEM | [Febi andika valendra](https://commons.wikimedia.org/wiki/File:Gunung_dempo_(cropped).jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| DUK | [Grant Davey](https://commons.wikimedia.org/wiki/File:Mt_Dukono.jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) |
| GMK | [A. Solihin (VSI)](https://commons.wikimedia.org/wiki/File:Gamkonora.jpg) | Domain publik |
| GML | [Fabio Achilli](https://commons.wikimedia.org/wiki/File:Pulau_Ternate_and_Gamalama_Volcano_from_the_North-west_Coast_of_Pulau_Tidore_(Tidore_Island),_The_Moluccas_(Maluku)_(15199602802).jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) |
| IBU | [Agus Karim (VSI)](https://commons.wikimedia.org/wiki/File:Gunung_Ibu.jpg) | Domain publik |
| IYA | [Felix Dance](https://commons.wikimedia.org/wiki/File:Iya_(25546756414).jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) |
| KAR | [Marwan Mohamad](https://commons.wikimedia.org/wiki/File:Puncak_Gunung_Karangetang.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| KER | [Uprising](https://commons.wikimedia.org/wiki/File:Uprising-mount_kerinci.jpg) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) |
| KRA | [Adhari Arief](https://commons.wikimedia.org/wiki/File:Anak_krakatau_sebelum_tsunami.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| LEW | [Flaviana Sogen](https://commons.wikimedia.org/wiki/File:PADANG_KASANG_DAN_GUNUNG_LEWOTOLOK-LEMBATA_NTT.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) |
| LOK | [Heidi Soosalu](https://commons.wikimedia.org/wiki/File:Tompaluan130910.JPG) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) |
| LWK | [A.I. van Aernsbergen, Tropenmuseum](https://commons.wikimedia.org/wiki/File:COLLECTIE_TROPENMUSEUM_Gezicht_op_het_eiland_Konga_en_de_dubbele_vulkaan_Lewotobi_die_bestaat_uit_de_Perampuan_en_de_Laki-Laki_TMnr_60007249.jpg) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) |
| MAR | [Dody.bukittinggi](https://commons.wikimedia.org/wiki/File:Gunung_Marapi_dalam_sensasi_Dua_Warna_(cropped).jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| MER | [Fahmi Widayat](https://commons.wikimedia.org/wiki/File:Pendidikan_Karakter_Dan_Nasionalisme.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| RAN | [Willem Rohi (VSI)](https://commons.wikimedia.org/wiki/File:Anak_Ranakah.jpg) | Domain publik |
| RAU | [Adri45an](https://commons.wikimedia.org/wiki/File:G.Raung%2713.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| RIN | [Suryanata budi](https://commons.wikimedia.org/wiki/File:KAGAGAHAN_RIJANI.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| SAN | [lasthib](https://commons.wikimedia.org/wiki/File:Pulau_sangeang.jpg) | [CC0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) |
| SIN | [Kenrick95](https://commons.wikimedia.org/wiki/File:Sinabung-Gundaling-20100913.JPG) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) |
| SLA | [Fajarbanyumas](https://commons.wikimedia.org/wiki/File:Gunung_Slamet_dari_Sawah_Limpakuwus.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| SMR | [Pambudiyoga](https://commons.wikimedia.org/wiki/File:Mount_Semeru.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| SOP | [Agus Solihin (VSI)](https://commons.wikimedia.org/wiki/File:Soputan.jpg) | Domain publik |
| SOR | [Tom Casadevall, USGS](https://commons.wikimedia.org/wiki/File:Sorikmarapi.jpg) | Domain publik |
| TAM | [NASA Expedition 20](https://commons.wikimedia.org/wiki/File:Mount_Tambora_Volcano,_Sumbawa_Island,_Indonesia.jpg) | Domain publik |

## Aturan yang dijaga
- Data potensi/kerentanan (KRB, ZKGT, prakiraan) **tidak** dimodelkan ulang; hanya dibaca & ditampilkan.
- Status/tingkat aktivitas/rekomendasi ditampilkan **verbatim** dari MAGMA.
- Informasi turunan Lensa (ekstraksi, diff, kategori, kasus mirip, jarak) diberi label turunan.
- Data OSM (ODbL) disimpan dalam file/tabel terpisah dari data MAGMA.
- Lensa tidak menerbitkan ulang CAP dan tidak menarik tile WMS secara massal.

## Tabel lokal utama
`responses` (cache mentah + waktu ambil), `rekomendasi_versi`/`rekomendasi_field`,
`kajian`, `desa`, `fasilitas`, `area_cache`, `kesesuaian`.
Snapshot bebas kredensial: `backend/data/snapshot.sqlite`.

---

# Data gunung api dan gerakan tanah (Lensa data science)

## DATA.md — Data Gerakan Tanah (Peran B)

Kontrak data dan fungsi yang diserahkan B ke A (endpoint) dan D (tampilan). B tidak menulis endpoint. Semua data berasal dari MAGMA Indonesia, PVMBG, lewat `lensa/gateway.py` dengan cache di `data/snapshot.sqlite`.

### Cara membangun ulang

```bash
python -m gerakantanah.pull_gt     # 15 halaman daftar + 214 detail (ter-cache; aman diulang)
python -m gerakantanah.kajian      # bangun tabel kajian dari cache, tanpa memanggil API
python -m gerakantanah.lokasi      # cetak sebaran per kabupaten/kota
python -m gerakantanah.lokasi -7.40 107.85 25   # contoh kajian_sekitar + zona_resmi di satu titik
```

### Tabel `kajian` (satu baris per kajian PVMBG)

| Kolom | Isi | Catatan tampil |
|---|---|---|
| `id`, `judul`, `pelapor`, `tanggal`, `iso_datetime` | Dari API | Judul tampil apa adanya |
| `provinsi`, `kabupaten_kota`, `kecamatan`, `kelurahan` | Huruf besar, misalnya `KABUPATEN GARUT` | |
| `wilayah_sumber` | `api` / `judul` / kosong | `judul` berarti dibaca Lensa dari judul kajian. Kalau ditampilkan, beri keterangan "wilayah dibaca dari judul kajian" |
| `lat`, `lon`, `koordinat_sumber` | Hanya dari API, hanya kalau valid | Lensa tidak melakukan geocoding |
| `koordinat_catatan` | Alasan koordinat API ditolak (0,0 atau di luar Indonesia) | Untuk audit, tidak perlu tampil |
| `lahan_relokasi`, `relokasi_bukti` | 1 kalau judul memuat "relokasi"/"hunian tetap"/"huntap" | **Pisahkan** kajian lahan relokasi dari kajian kejadian di tampilan dan hitungan |
| `deskripsi_teks` | Deskripsi tanpa HTML | Isi tidak diubah |
| `kerentanan_teks` | Dari daftar API (19 kajian) | |
| `rekomendasi_butir_json` | Butir dari field `rekomendasi` API (40 kajian) | |
| `rekomendasi_teks`, `rekomendasi_sumber` | Teks rekomendasi; sumbernya `detail.rekomendasi` atau `bagian_deskripsi` | Kosong (37 kajian) → tampilkan tautan "Baca laporan lengkap di MAGMA" |
| `share_url` | Tautan laporan di MAGMA | Wajib ada di setiap kartu kajian |
| `fetched_at`, `sumber` | Waktu ambil (UTC); "MAGMA Indonesia, PVMBG" | Footer |

### Fungsi (`gerakantanah/lokasi.py`)

#### `kajian_sekitar(lat, lon, radius_km=10, con=None, batas=20)`
- Jarak haversine garis lurus, terdekat dulu. Radius maksimal 100 km. Koordinat divalidasi (di Indonesia, dibulatkan 4 desimal).
- Keluaran: `{lat, lon, radius_km, jumlah, hasil: [{id, judul, tanggal, kabupaten_kota, kecamatan, lat, lon, jarak_km, lahan_relokasi, url, diambil}], sumber, turunan: true, dihitung_at, catatan}`.
- `catatan` **wajib tampil**: hanya 20 dari 214 kajian punya koordinat valid, jadi daftar ini tidak lengkap. Sarankan pencarian per kabupaten.

#### `zona_resmi(lat, lon, fetcher=None, waktu=None)`
- Lapisan `pmbgi:zkgt_indonesia` dan `pmbgi:prakiraan_{tahun}_{bulan}` (bulan berjalan menurut WIB).
- `fetcher(path, params) -> (http_status, body)` bisa disuntik, sehingga nanti bisa lewat **proxy WMS milik A**. Bawaannya `Gateway.get` dengan cache 24 jam.
- Keluaran per lapisan: `status` = `ada_zona` / `tidak_ada_zona` / `tidak_dapat_diperiksa`, plus `zona[].tampil` (label Lensa + nilai PVMBG apa adanya).
- Gagal-tertutup: kalau proxy/API mati, statusnya `tidak_dapat_diperiksa`, **bukan** "tidak ada zona".
- Nilai seperti "Tinggi"/"Menengah" adalah kata PVMBG dan tampil sebagai kutipan atribut peta. Lensa tidak menambah kata penilaian sendiri.
- Tampilkan kedua lapisan **terpisah** dengan namanya. Keduanya bisa berbeda di titik yang sama, terutama di tepi poligon (lihat `docs/EVALUATION.md` §9).

#### `sebaran_kabupaten(con=None, provinsi=None)`
Jumlah kajian per kabupaten/kota, dipisah antara kejadian gerakan tanah dan lahan relokasi, beserta tanggal pertama/terakhir. Dipakai untuk **pembanding kabupaten** (keputusan tim: Garut dibandingkan dengan kabupaten lain).

| Kabupaten | Kajian | Kejadian | Lahan relokasi |
|---|---|---|---|
| Garut | 18 | 13 | 5 |
| Bandung Barat | 16 | 14 | 2 |
| Cianjur | 16 | 14 | 2 |
| Sukabumi | 12 | 7 | 5 |
| Banjarnegara (Jawa Tengah) | 9 | 9 | 0 |

Kalimat yang boleh dipakai: "Di MAGMA terdapat 18 kajian PVMBG untuk Kabupaten Garut (Feb 2024 – Nov 2026), terbanyak di antara 73 kabupaten/kota yang punya kajian di API." Kalimat yang **tidak** boleh dipakai: apa pun yang menyimpulkan Garut "paling rawan". Jumlah kajian bergantung pada permintaan daerah, bukan pada jumlah kejadian.

### Batasan yang harus diketahui A dan D
- Filter kabupaten di API (`city_code`) hanya menemukan kajian yang kolom wilayahnya terisi (38 dari 214). Pakai tabel `kajian`, jangan filter API.
- Koordinat valid hanya 20. Fitur peta kajian akan tampak jarang, dan itu harus dikatakan terang di UI.
- Pemotongan bagian rekomendasi dari deskripsi berbasis aturan dan belum punya set berlabel (lihat EVALUATION §9).
- Data diambil 11 Des 2026. Kajian baru tidak masuk sampai `pull_gt` dijalankan ulang.
