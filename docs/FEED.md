# Feed rekomendasi Lensa (P3)

Feed adalah **catatan perubahan dokumen yang ditarik oleh sistem lain** (misalnya sistem booking pendakian atau
SOP pengelola). Bukan notifikasi dan bukan kanal peringatan. Isinya diturunkan dari teks rekomendasi PVMBG di MAGMA.

| Endpoint (milik A) | Isi | Pembuat isi (B) |
|---|---|---|
| `GET /api/rekomendasi/{code}/terkini.json` | Versi rekomendasi terkini + perubahan dari versi sebelumnya | `lensa.feed_rekomendasi.terkini_json` |
| `GET /feed/perubahan-rekomendasi.atom` | Atom 1.0: satu entri per versi rekomendasi, terbaru dulu (maks. 50) | `lensa.feed_rekomendasi.atom_perubahan` |

Contoh nyata (data Semeru, snapshot beku 11 Des 2026): [contoh_feed/terkini_SMR.json](contoh_feed/terkini_SMR.json)
dan [contoh_feed/perubahan-rekomendasi.atom](contoh_feed/perubahan-rekomendasi.atom).

## `terkini.json`
| Field | Arti |
|---|---|
| `code`, `nama_gunung` | Gunung api |
| `sumber`, `diterbitkan`, `diambil`, `kedaluwarsa`, `umur_s` | Atribut wajib. `diterbitkan` = tanggal laporan terakhir yang memuat teks ini; `diambil` = kapan Lensa mengambilnya |
| `tampil` | **`false` → jangan tampilkan teks.** Ada `alasan` ("tidak dapat diverifikasi — lihat MAGMA") |
| `status` | `ada` · `tidak_dapat_diverifikasi` (diambil lebih dari 15 menit lalu) · `belum_tersedia` |
| `versi_terkini.teks_verbatim` | Teks PVMBG apa adanya. **Jangan diparafrase** |
| `versi_terkini.field[]` | Jarak terstruktur: `nilai_km`, `bentuk` (radius/sektoral/sempadan_sungai/tidak_dinyatakan), `makna` (larangan/potensi_bahaya/pembolehan/null), `sektor`, `sungai[]`, `batas`. Hanya butir yang yakin |
| `versi_terkini.sasaran[]` | Pihak yang disapa (masyarakat, pengunjung, wisatawan, pendaki, …) |
| `perubahan_dari_versi_sebelumnya` | `ringkasan` (satu kalimat netral) dan `entitas` (jarak/arah/sungai yang dihapus dan ditambah) |
| `label_data` | Hanya pada mode beku: "Data per …; akses API kompetisi telah berakhir" |
| `turunan`, `catatan_turunan`, `disclaimer` | Selalu ada; label "Informasi turunan Lensa, bukan informasi resmi PVMBG" wajib tampil di dekat field turunan |

## Atom
Satu `<entry>` per versi unik rekomendasi (`urn:lensa:rekomendasi:{code}:v{n}`), `updated` = tanggal versi itu pertama
tercatat, tautan `alternate` ke halaman MAGMA dan `related` ke `terkini.json`. `<content type="text">` berisi ringkasan
perubahan, **teks PVMBG apa adanya**, catatan arsip (berganti-ganti, arsip berlubang), serta sumber dan disclaimer.

## Batasan yang jujur
- Tanggal entri adalah tanggal Lensa **pertama melihat** teks itu, bukan tanggal PVMBG menerbitkannya.
- Jarak, bentuk, makna, sektor, sungai adalah hasil ekstraksi Lensa. Akurasinya ada di `docs/EVALUATION.md` §7.2;
  sektor, sungai, dan batas belum berlabel.
- Riwayat hanya sepanjang arsip yang Lensa miliki (Semeru sejak Jun 2024, Guntur dan Papandayan sejak Des 2025).

## Menyambungkan di A
```python
from lensa.feed_rekomendasi import terkini_json, atom_perubahan
# versi_unik: daftar versi urut waktu (lensa.lembar.muat_versi_unik, atau dibangun dari var_report)
terkini_json(code, versi_unik, nama_gunung=nama, diambil=fetched_at, mode_beku=frozen)
atom_perubahan({code: (nama, versi_unik) for ...}, base_url=BASE_URL)
```
Uji: `tests/test_feed_rekomendasi.py` (tanpa jaringan).
