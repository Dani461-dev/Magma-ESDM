# Modul Gunung Api (peran B)

Mengubah laporan aktivitas gunung api (VAR) MAGMA menjadi data yang benar, terukur akurasinya, dan bisa dijelaskan ke orang awam, **tanpa menafsirkan status**.

## Alur

```
MAGMA API ──► lensa/gateway.py ──► data/snapshot.sqlite (raw_response)
                                         │
       gunungapi/parse_var.py ◄──────────┤  parser kalimat gempa (gagal-aman)
       gunungapi/build_kartu.py ─────────┼─► gunung_kartu, gunung_kartu_gempa
       gunungapi/rekomendasi_versi.py ───┴─► rekomendasi_versi
       gunungapi/evaluate.py + audit_arsip.py ─► data/evaluation.json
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

# 3. evaluasi
python -m gunungapi.evaluate       # set uji dibekukan (hash dicek)
python -m gunungapi.audit_arsip    # parser pada seluruh arsip
python -m pytest tests -q
```

## Kontrak data untuk D (tampilan)

### `gunung_kartu` (satu baris per gunung)
| Kolom | Isi | Cara tampil |
|---|---|---|
| `code`, `nama` | Kode dan nama gunung | — |
| `noticenumber`, `tanggal`, `jenis_laporan`, `periode` | Laporan sumber, misalnya `6 Jam`, `12:00-18:00 WIB` | "Laporan 6 Jam, 11 Des 2026 pukul 12:00–18:00 WIB" |
| `status_level_di_laporan` | Angka level di laporan | **Jangan ditampilkan sebagai status.** Status wajib dari `status_resmi(code)` milik A |
| `rekomendasi_verbatim` | Rekomendasi PVMBG apa adanya | Kotak "Yang diminta PVMBG", `data-verbatim`, escape HTML, pertahankan baris baru |
| `share_url` | Tautan laporan di MAGMA | Tautan "Lihat di MAGMA" |
| `pembanding_label`, `pembanding_n_laporan`, `pembanding_mulai_pasti` | Jendela statistik | Tampilkan `pembanding_label` apa adanya. **Kalau level dari `status_resmi(code)` ≠ `status_level_di_laporan`** (status baru berubah dan VAR belum menyusul), sembunyikan median/tertinggi dan tampilkan hanya angka laporan terbaru |
| `fetched_at` | Waktu Lensa mengambil data (UTC) | Footer "Diambil ..." |

### `gunung_kartu_gempa` (satu baris per kalimat gempa di laporan terbaru)
| Kolom | Isi |
|---|---|
| `kalimat_asli` | Kalimat dari MAGMA, selalu tersedia |
| `tampilkan` | `angka` → boleh tampilkan `jenis` + `jumlah`; `kalimat_asli` → tampilkan kalimatnya saja |
| `jenis`, `jumlah`, `amp_*`, `sp_*`, `dur_*` | Hasil parse (mm / detik) |
| `penjelasan`, `penjelasan_sumber` | Teks "Artinya: ..." beserta label sumbernya (**wajib ikut ditampilkan**) |
| `median_jumlah`, `maks_jumlah`, `n_pembanding` | "median X kali, tertinggi Y kali (dari N laporan 6 Jam)". Kosong → jangan tampilkan |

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
- Pengiriman ntfy aktif hanya kalau `NTFY_URL` dan `NTFY_TOKEN` diset (server self-host milik A). Tanpa itu: dry-run.
- Topik: `lensa-lumajang` (Semeru), `lensa-garut` (Guntur, Papandayan), selain itu `lensa-<nama-gunung>`.

## Aturan yang dijaga modul ini
- Status tidak pernah dibuat dari angka; teks status hanya dari `status_resmi()`.
- Parser gagal-aman: kalau ada angka yang tidak terbaca atau nilai tidak wajar, `tampilkan = kalimat_asli`.
- Statistik hanya membandingkan laporan dengan periode yang sama (6 Jam vs 6 Jam) dan hanya dalam rangkaian arsip yang tersambung.
- Tanpa kata penilaian ("tinggi", "meningkat", "normal", "aman"); dicek oleh `tests/test_kata_terlarang_b.py`.
- Semua penjelasan istilah berlabel "Penjelasan Lensa, bukan glosarium resmi PVMBG (perlu verifikasi)", karena glosarium MAGMA tidak dapat diakses (404) saat dicek.
