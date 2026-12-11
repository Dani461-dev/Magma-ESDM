# DATA.md — Data Gerakan Tanah (Peran B)

Kontrak data dan fungsi yang diserahkan B ke A (endpoint) dan D (tampilan). B tidak menulis endpoint. Semua data berasal dari MAGMA Indonesia, PVMBG, lewat `lensa/gateway.py` dengan cache di `data/snapshot.sqlite`.

## Cara membangun ulang

```bash
python -m gerakantanah.pull_gt     # 15 halaman daftar + 214 detail (ter-cache; aman diulang)
python -m gerakantanah.kajian      # bangun tabel kajian dari cache, tanpa memanggil API
python -m gerakantanah.lokasi      # cetak sebaran per kabupaten/kota
python -m gerakantanah.lokasi -7.40 107.85 25   # contoh kajian_sekitar + zona_resmi di satu titik
```

## Tabel `kajian` (satu baris per kajian PVMBG)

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

## Fungsi (`gerakantanah/lokasi.py`)

### `kajian_sekitar(lat, lon, radius_km=10, con=None, batas=20)`
- Jarak haversine garis lurus, terdekat dulu. Radius maksimal 100 km. Koordinat divalidasi (di Indonesia, dibulatkan 4 desimal).
- Keluaran: `{lat, lon, radius_km, jumlah, hasil: [{id, judul, tanggal, kabupaten_kota, kecamatan, lat, lon, jarak_km, lahan_relokasi, url, diambil}], sumber, turunan: true, dihitung_at, catatan}`.
- `catatan` **wajib tampil**: hanya 20 dari 214 kajian punya koordinat valid, jadi daftar ini tidak lengkap. Sarankan pencarian per kabupaten.

### `zona_resmi(lat, lon, fetcher=None, waktu=None)`
- Lapisan `pmbgi:zkgt_indonesia` dan `pmbgi:prakiraan_{tahun}_{bulan}` (bulan berjalan menurut WIB).
- `fetcher(path, params) -> (http_status, body)` bisa disuntik, sehingga nanti bisa lewat **proxy WMS milik A**. Bawaannya `Gateway.get` dengan cache 24 jam.
- Keluaran per lapisan: `status` = `ada_zona` / `tidak_ada_zona` / `tidak_dapat_diperiksa`, plus `zona[].tampil` (label Lensa + nilai PVMBG apa adanya).
- Gagal-tertutup: kalau proxy/API mati, statusnya `tidak_dapat_diperiksa`, **bukan** "tidak ada zona".
- Nilai seperti "Tinggi"/"Menengah" adalah kata PVMBG dan tampil sebagai kutipan atribut peta. Lensa tidak menambah kata penilaian sendiri.
- Tampilkan kedua lapisan **terpisah** dengan namanya. Keduanya bisa berbeda di titik yang sama, terutama di tepi poligon (lihat `docs/EVALUATION.md` §9).

### `sebaran_kabupaten(con=None, provinsi=None)`
Jumlah kajian per kabupaten/kota, dipisah antara kejadian gerakan tanah dan lahan relokasi, beserta tanggal pertama/terakhir. Dipakai untuk **pembanding kabupaten** (keputusan tim: Garut dibandingkan dengan kabupaten lain).

| Kabupaten | Kajian | Kejadian | Lahan relokasi |
|---|---|---|---|
| Garut | 18 | 13 | 5 |
| Bandung Barat | 16 | 14 | 2 |
| Cianjur | 16 | 14 | 2 |
| Sukabumi | 12 | 7 | 5 |
| Banjarnegara (Jawa Tengah) | 9 | 9 | 0 |

Kalimat yang boleh dipakai: "Di MAGMA terdapat 18 kajian PVMBG untuk Kabupaten Garut (Feb 2024 – Nov 2026), terbanyak di antara 73 kabupaten/kota yang punya kajian di API." Kalimat yang **tidak** boleh dipakai: apa pun yang menyimpulkan Garut "paling rawan". Jumlah kajian bergantung pada permintaan daerah, bukan pada jumlah kejadian.

## Batasan yang harus diketahui A dan D
- Filter kabupaten di API (`city_code`) hanya menemukan kajian yang kolom wilayahnya terisi (38 dari 214). Pakai tabel `kajian`, jangan filter API.
- Koordinat valid hanya 20. Fitur peta kajian akan tampak jarang, dan itu harus dikatakan terang di UI.
- Pemotongan bagian rekomendasi dari deskripsi berbasis aturan dan belum punya set berlabel (lihat EVALUATION §9).
- Data diambil 11 Des 2026. Kajian baru tidak masuk sampai `pull_gt` dijalankan ulang.
