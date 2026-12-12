# Modul Gunung Api (peran B)

Mengubah laporan aktivitas gunung api (VAR) MAGMA menjadi data yang benar, terukur akurasinya, dan bisa dijelaskan ke orang awam, **tanpa menafsirkan status**.

## Alur

```
MAGMA API ──► lensa/gateway.py ──► data/snapshot.sqlite (raw_response)
                                         │
       gunungapi/parse_var.py ◄──────────┤  parser kalimat gempa (gagal-aman)
       gunungapi/build_kartu.py ─────────┼─► gunung_kartu, gunung_kartu_gempa
       gunungapi/rekomendasi_versi.py ───┼─► rekomendasi_versi, rekomendasi_versi_unik
       gunungapi/ekstraksi_rekomendasi.py┴─► rekomendasi_field (jarak_km + bentuk + makna, sasaran)
       gunungapi/evaluate*.py + audit_arsip.py ─► data/evaluation.json
```

## Perintah

```bash
# 1. tarik data (pakai cache; aman dijalankan ulang)
python -m gunungapi.pull_var sampel                 # sampel label (72 panggilan)
python -m gunungapi.pull_var arsip GUN 2025-12-01   # arsip per gunung
python -m gunungapi.pull_var arsip SMR 2024-07-01

# 2. bangun tabel
python -m gunungapi.build_kartu
python -m gunungapi.rekomendasi_versi SMR GUN PAP
python -m gunungapi.ekstraksi_rekomendasi           # sesudah rekomendasi_versi

# 3. evaluasi
python -m gunungapi.evaluate       # set uji dibekukan (hash dicek)
python -m gunungapi.evaluate_entitas
python -m gunungapi.evaluate_konteks semua
python -m gunungapi.audit_arsip    # parser pada seluruh arsip
python -m pytest tests -q
```

## Kontrak data untuk D (tampilan)

### `gunung_kartu` (satu baris per gunung)
| Kolom | Isi | Cara tampil |
|---|---|---|
| `code`, `nama` | Kode dan nama gunung | — |
| `noticenumber`, `tanggal`, `jenis_laporan`, `periode` | Laporan sumber, misalnya `6 Jam`, `12:00-18:00 WIB` | "Laporan 6 Jam, 11 Des 2026 pukul 12:00–18:00 WIB" |
| `rekomendasi_verbatim` | Rekomendasi PVMBG apa adanya | Kotak "Yang diminta PVMBG", `data-verbatim`, escape HTML, pertahankan baris baru |
| `share_url` | Tautan laporan di MAGMA | Tautan "Lihat di MAGMA" |
| `fetched_at` | Waktu Lensa mengambil data (UTC) | Footer "Diambil ..." |

### `gunung_kartu_gempa` (satu baris per kalimat gempa di laporan terbaru)
| Kolom | Isi |
|---|---|
| `kalimat_asli` | Kalimat dari MAGMA, **selalu ditampilkan apa adanya** |
| `jenis` | Jenis gempa yang dikenali parser; kosong kalau parser tidak yakin |
| `penjelasan`, `penjelasan_sumber` | Teks "Artinya: ..." beserta label sumbernya (**wajib ikut ditampilkan**). Kosong → tanpa penjelasan |

Statistik pembanding (median/tertinggi) **dicoret di panduan v3.5** dan tidak ada lagi di tabel ini.

### `rekomendasi_versi` (satu baris per perubahan teks)
| Kolom | Isi |
|---|---|
| `versi_ke`, `mulai_tanggal`, `terakhir_tanggal`, `jumlah_laporan` | Rentang berlakunya versi menurut arsip |
| `sama_dengan_versi` | Kalau tidak kosong, teks ini identik dengan versi tersebut (teks kembali ke versi lama) |
| `teks_verbatim` | Teks asli |
| `diff_json` | List `{op: sama/hapus/tambah, teks}` untuk tampilan berdampingan |
| `perubahan_entitas_json` | `{jarak/arah/sungai: {dihapus, ditambah}}` → bagian yang **disorot** |

### `rekomendasi_versi_unik` (dianjurkan untuk tampilan riwayat)
Satu baris per teks berbeda, urut menurut kemunculan pertama: `pertama_tanggal`, `terakhir_tanggal`, `jumlah_laporan`, `berganti_ganti` (teks pernah muncul bolak-balik dengan teks lain), `celah_arsip_sebelum` (arsip berlubang; versi mungkin berlaku lebih awal), `diff_json`, `perubahan_entitas_json`.

### `rekomendasi_field` (field terstruktur per versi unik; informasi turunan)
| Kolom | Isi |
|---|---|
| `code`, `urutan_versi`, `hash` | Menunjuk ke `rekomendasi_versi_unik` |
| `field` | `jarak_km` atau `sasaran` |
| `nilai` | Teks asli angka ("13 km", "500 meter") atau nama sasaran |
| `nilai_km` | Jarak dalam km |
| `bentuk` | `radius` / `sektoral` / `sempadan_sungai` / `tidak_dinyatakan` (kosong bila tidak yakin) |
| `makna` | `larangan` / `potensi_bahaya` / `pembolehan`, atau kosong bila teks tidak menyatakannya |
| `sektor`, `sungai_json`, `batas` | Nama arah, daftar nama sungai (JSON), dan "maksimal"; **belum berlabel**, perlakukan sebagai petunjuk |
| `yakin` | **0 → jangan tampilkan sebagai angka terstruktur**; cukup kalimat asli |
| `kutipan` | Potongan kalimat asli di sekitar angka (untuk tooltip/sorotan) |
| `turunan`, `catatan` | Selalu 1 dan "Informasi turunan Lensa, bukan informasi resmi PVMBG"; label ini wajib tampil |

Contoh Semeru (versi terkini): 13 km `sektoral`/`larangan` (tenggara, Kobokan), 500 meter `sempadan_sungai`/`larangan`, 17 km `tidak_dinyatakan`/`potensi_bahaya`, 5 km `radius`/`larangan`. Akurasi dan batasannya ada di `docs/EVALUATION.md` §7.2.

## Cek titik (`lensa/cek_titik.py`)
`cek_titik(gw, lat, lon)` menghasilkan `{lat, lon, diperiksa_at, hasil: [...], catatan}`. Setiap elemen `hasil` berisi:
- `nama_lapisan`
- `status`: `ada_zona` / `tidak_ada_zona` / `tidak_dapat_diperiksa`
- `zona`: `[{tampil: [{label, nilai, terpotong}], atribut_lengkap}]`

Aturan tampil:
- `tidak_dapat_diperiksa` → "belum dapat diperiksa — lihat MAGMA". **Jangan** tulis "tidak ada zona".
- `terpotong = true` → tambahkan catatan bahwa teks terpotong di sumber peta.
- `catatan` ("Ketiadaan zona … tidak berarti tidak ada bahaya …") wajib tampil.
- Validasi input sudah ada (`InputTidakValid`); tangkap dan tampilkan pesannya.

## Feed CAP (`lensa/feed_cap.py`)
- `python -m lensa.feed_cap pantau 60`: cek feed setiap ≥ 30 detik; entri disimpan di tabel `cap_entry`.
- Notifikasi hanya untuk **VEN berstatus Actual**; isinya headline + instruksi PVMBG apa adanya + tautan + atribusi.
- Notifikasi ntfy **dicoret di panduan v3.5**. Kodenya tetap dry-run dan tidak dipakai. Pembacaan VEN masih berguna sebagai pembanding opsional (poligon CAP vs jarak rekomendasi).

## Aturan yang dijaga modul ini
- Status tidak pernah dibuat dari angka; teks status hanya dari `status_resmi()`.
- Parser gagal-aman: kalau ada angka yang tidak terbaca atau nilai tidak wajar, `tampilkan = kalimat_asli`.
- Ekstraksi field gagal-tertutup per butir: `yakin = 0` → tampilkan kalimat asli saja.
- Tanpa kata penilaian ("tinggi", "meningkat", "normal", "aman"); dicek oleh `tests/test_kata_terlarang_b.py`.
- Semua penjelasan istilah berlabel "Penjelasan Lensa, bukan glosarium resmi PVMBG (perlu verifikasi)", karena glosarium MAGMA tidak dapat diakses (404) saat dicek.

## Cek titik + rekomendasi gunung sekitar (`lensa/rekomendasi_titik.py`, P7)
`cek_titik_lengkap(gw, lat, lon, sumber, radius_km=50, maks=3, maks_umur_s=900, mode_beku=False)` memanggil
`cek_titik` (atribut zona apa adanya) lalu menambahkan kunci `gunung_api_terdekat`:

| Field | Isi |
|---|---|
| `status` | `ada` · `tidak_ada_dalam_radius` (berisi `terdekat` + jarak) · `tidak_dapat_diperiksa` (gagal-tertutup; **bukan** "tidak ada gunung") |
| `daftar[]` | Maks. 3 gunung dalam radius, terdekat dulu; gunung yang disebut atribut peta zona (`NAMOBJ`) didahulukan dan ditandai `disebut_pada_peta_zona` |
| `daftar[].jarak_km` | Garis lurus ke koordinat gunung pada daftar MAGMA, bukan jarak evakuasi |
| `daftar[].rekomendasi` | `tampil`, `teks_verbatim`, `diterbitkan`, `noticenumber`, `diambil`, `umur_s`, `kedaluwarsa`, `sumber_url`. Kalau `tampil = false` ada `alasan`; **jangan** tampilkan teks lain |
| `daftar[].jarak_terstruktur[]` | Butir yang yakin dari ekstraktor (nilai_km, bentuk, makna, sektor, sungai, batas); wajib berlabel turunan |

Kebijakan: teks rekomendasi yang diambil lebih lama dari 15 menit **disembunyikan**, kecuali `mode_beku=True`
(snapshot beku) yang menampilkannya dengan `label_data` "Data per …". Lensa tidak menyimpulkan apa pun tentang
titik (tidak ada "di dalam/di luar radius", tidak ada status gunung).

`sumber` ada dua: `SumberSnapshotB(con)` (tabel `raw_response` B) dan `SumberLensaDB(con)` (tabel `volcano` +
`var_report` milik A). Untuk A, cukup ganti pemanggilan di `_do_cek_titik` (`lensa/app/routers/api.py`):

```python
from lensa.rekomendasi_titik import cek_titik_lengkap, SumberLensaDB
res = cek_titik_lengkap(_GWAdapter(client), lat, lon, SumberLensaDB(con), mode_beku=frozen)
```
Uji: `tests/test_rekomendasi_titik.py` (tanpa jaringan).
