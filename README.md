# Lensa MAGMA

**Ingatan per kabupaten atas kajian dan rekomendasi resmi PVMBG, dari MAGMA API.**

MAGMA API Hackathon 2026 · PVMBG – Badan Geologi · Repo: [github.com/Dani461-dev/Magma-ESDM](https://github.com/Dani461-dev/Magma-ESDM)

> Lensa bukan kanal peringatan resmi PVMBG. Lensa tidak memprediksi bencana, tidak membuat status sendiri, dan tidak menulis ulang rekomendasi. Semua informasi resmi dikutip apa adanya, lengkap dengan sumber dan waktu terbit.

---

## Masalah

PVMBG sudah mengirim status dan rekomendasi ke daerah lewat surat, telepon, SMS, dan grup WhatsApp. Masalahnya muncul **setelah** informasi itu sampai:

- Kajian lama tersimpan sebagai laporan panjang yang terpisah-pisah, sehingga sulit **ditemukan kembali**.
- Rekomendasi berubah dari waktu ke waktu (radius, sektor, sungai), dan perubahannya sulit **dibandingkan**.
- Laporan ditulis dalam bahasa teknis. Angka gempa, misalnya, ditulis sebagai kalimat panjang yang sulit **dipakai** saat keputusan harus diambil.

Pengguna utama Lensa adalah staf BPBD kabupaten. Pengguna kedua adalah perangkat desa dan relawan.

## Fitur

| Fitur | Isi | Status |
|---|---|---|
| **Kartu gunung api** | Angka gempa terbaru dari laporan PVMBG, penjelasan istilah, median dan nilai tertinggi sejak status saat ini berlaku, serta rekomendasi PVMBG apa adanya | Data selesai · tampilan oleh D |
| **Riwayat perubahan rekomendasi** | Setiap versi teks rekomendasi, perubahan jarak/arah/sungai yang disorot, dan penanda teks yang berganti-ganti | Data selesai · tampilan oleh D |
| **Cek titik** | Satu koordinat dicek terhadap peta resmi PVMBG (Zona Kerentanan Gerakan Tanah, KRB Gunung Api, Zona Rekomendasi), dengan atribut ditampilkan apa adanya | Selesai (modul) |
| **Feed laporan letusan** | Mendeteksi laporan letusan (VEN) baru dari feed CAP MAGMA dan menyiapkan notifikasi ntfy per kabupaten | Selesai (modul) · server ntfy oleh A |
| **Buku besar kajian gerakan tanah** | Semua kajian PVMBG per kabupaten, jenis rekomendasi terbanyak, dan kasus mirip | Dikerjakan C |
| **Status resmi + uji kesesuaian** | Satu fungsi status yang selalu sama dengan MAGMA, gagal-tertutup | Dikerjakan A |
| **Halaman web, lembar cetak** | FastAPI + Jinja2 | Dikerjakan D |

Contoh keluaran kartu, dari data asli 11 Des 2026:

```
Gunung Semeru — [status resmi dari MAGMA]
Laporan 6 Jam 2026-12-11 pukul 12:00-18:00 WIB

Yang diminta PVMBG (kutipan asli):
1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan,
   sejauh 13 km dari puncak (pusat erupsi). ...

Letusan/Erupsi: 29 kali
  Artinya: Getaran yang tercatat saat gunung melontarkan material (abu, batu, gas) dari kawah.
  Sejak status saat ini berlaku (2025-11-29): median 21 kali, tertinggi 54 kali
  (dari 1504 laporan 6 Jam).

Informasi turunan Lensa, bukan informasi resmi PVMBG.
Sumber: MAGMA Indonesia, PVMBG · Aplikasi ini bukan kanal peringatan resmi PVMBG.
```

## Cara kerja

```
MAGMA API ──► lensa/gateway.py  (satu pintu: token dipakai ulang, ≤40 permintaan/menit,
                 │                 kuota harian, cache SQLite, daftar endpoint yang diizinkan)
                 ▼
          data/snapshot.sqlite   (respons mentah + endpoint + waktu ambil)
                 │
   ┌─────────────┼──────────────────────────┬──────────────────────┐
   ▼             ▼                          ▼                      ▼
 parse_var   rekomendasi_versi         lensa/cek_titik        lensa/feed_cap
 (kalimat    (versi teks, diff,        (WMS GetFeatureInfo,   (feed CAP → VEN baru
  gempa →     jarak/arah/sungai)        atribut apa adanya)    → ntfy, dry-run)
  tabel)
   │
   ▼
 build_kartu  →  tabel gunung_kartu, gunung_kartu_gempa, rekomendasi_versi(_unik)
```

Prinsip yang dijaga di kode dan diuji otomatis:
- **Kutipan apa adanya.** Rekomendasi dan atribut peta tidak diubah. Penjelasan buatan Lensa selalu diberi label.
- **Gagal-aman.** Kalau parser tidak yakin, yang tampil adalah kalimat aslinya. Kalau API tidak dapat dihubungi, yang tampil "belum dapat diperiksa", bukan "tidak ada zona".
- **Status hanya dari satu sumber.** Angka level yang terselip di data lain, misalnya di layer peta, tidak pernah ditampilkan.
- **Tanpa kata penilaian.** Teks buatan Lensa tidak memakai kata seperti "aman", "tinggi", "meningkat", atau "prediksi".

## Pemanfaatan MAGMA API

| Endpoint | Dipakai untuk |
|---|---|
| `POST /api/login/stakeholder` | Token, sekali per hari dan dipakai ulang |
| `GET /api/v2/volcano/list`, `/list/status-date` | Daftar gunung dan status resmi |
| `GET /api/v2/volcano/var/{code}`, `/var/filter` | Arsip laporan aktivitas: kalimat gempa, rekomendasi, status historis |
| `GET /api/v2/volcano/ven/latest` | Laporan letusan terbaru |
| `GET /api/v2/ground-movement`, `/filter`, `/{id}` | Kajian gerakan tanah (peran C) |
| `GET /api/v2/area/provinces`, `/cities`, `/districts` | Kode wilayah untuk filter |
| `GET /api/public/cap/feed`, `/cap/ven/{uuid}` | Deteksi laporan letusan baru, instruksi, dan poligon zona |
| `GET /api/public/geohazard/map-layer/wms` (GetFeatureInfo) | Cek titik terhadap ZKGT, KRB GA, dan Zona Rekomendasi |

Temuan dari pemakaian API dan usulan field terstruktur untuk PVMBG ada di [docs/SCHEMA_PROPOSAL.md](docs/SCHEMA_PROPOSAL.md). Contohnya, tanggal mulai berlakunya status belum tersedia di API, dan angka gempa hanya ada dalam bentuk kalimat.

## Akurasi

Rincian dan batasannya ada di [docs/EVALUATION.md](docs/EVALUATION.md).

| Yang diuji | Data | Hasil (set uji beku, dijalankan sekali) |
|---|---|---|
| Parser kalimat gempa | 150 kalimat dari 6 gunung, 2016–2026 (50 pengembangan + 100 uji) | 100 dari 100 kalimat benar di semua kolom; 0 salah baca diam-diam |
| Parser pada seluruh arsip | 13.000 kalimat unik | 0 kalimat tidak terbaca; tidak ada jenis gempa baru |
| Ekstraksi jarak/arah/sungai | 32 teks rekomendasi (uji: 17 teks dari 3 gunung yang tidak dipakai saat menyetel) | 16 dari 17 teks tepat |

Label dibuat dengan bantuan AI dan sedang ditinjau tim (lihat [AI_USAGE.md](AI_USAGE.md)).

## Teknologi

Python 3.11 · httpx · SQLite · defusedxml · python-dotenv · pytest · GitHub Actions.
Direncanakan untuk tampilan: FastAPI, Jinja2, MapLibre + OpenFreeMap, ntfy (self-host), Docker.
AI tidak dipakai saat aplikasi berjalan.

## Instalasi

```bash
git clone https://github.com/Dani461-dev/Magma-ESDM.git
cd Magma-ESDM
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

Buat `.env` di folder utama. Kredensial dari panitia hanya dipegang peran A dan **jangan pernah di-commit**:

```
MAGMA_APP_ID=...
MAGMA_SECRET_KEY=...
# opsional, untuk mengirim notifikasi:
NTFY_URL=https://ntfy.contoh.id
NTFY_TOKEN=...
```

## Menjalankan

```bash
# Uji (tanpa jaringan, tanpa .env)
python -m pytest tests -q

# Tarik data (ter-cache; aman dijalankan ulang)
python -m gunungapi.pull_var arsip SMR 2024-07-01
python -m gunungapi.pull_var arsip GUN 2025-12-01
python -m gunungapi.pull_var arsip PAP 2025-12-01

# Bangun tabel kartu dan riwayat rekomendasi
python -m gunungapi.build_kartu
python -m gunungapi.rekomendasi_versi SMR GUN PAP

# Cek titik dan feed
python -m lensa.cek_titik -8.15 112.95
python -m lensa.feed_cap sekali          # atau: pantau 60

# Evaluasi
python -m gunungapi.evaluate
python -m gunungapi.evaluate_entitas
python -m gunungapi.audit_arsip
```

## Struktur folder

```
lensa/          gerbang API, cek titik, feed CAP
gunungapi/      parser, kartu gunung, riwayat rekomendasi, evaluasi (README: kontrak data untuk tampilan)
tests/          226 uji + fixture respons asli MAGMA
data/labels/    label manual dan hash set uji beku
data/evaluation.json   angka evaluasi
docs/           EVALUATION.md, SCHEMA_PROPOSAL.md
scripts/        penarik dan peringkas sampel awal
```

## Atribusi dan batasan

- Data: **MAGMA Indonesia, PVMBG – Badan Geologi**, melalui MAGMA API (akses hackathon).
- Aplikasi ini tidak memakai logo PVMBG, Badan Geologi, atau ESDM.
- Penjelasan istilah gempa ditulis oleh tim Lensa dan **belum** berupa kutipan glosarium resmi, karena glosarium MAGMA tidak dapat diakses saat pengembangan. Setiap penjelasan diberi label "perlu verifikasi".
- Arsip laporan aktivitas di API untuk gunung yang dipakai Lensa baru tersedia mulai 2016–2021. Statistik dihitung hanya dari arsip yang berhasil ditarik, dan jendelanya selalu disebutkan.
- Ketiadaan kajian atau zona di Lensa **tidak berarti tidak ada bahaya**.

## Tim

| Peran | Fokus |
|---|---|
| A — API & Infrastruktur | Gerbang API, status resmi, keamanan, deploy |
| B — Data Science Gunung Api | Parser, kartu gunung, riwayat rekomendasi, cek titik, feed |
| C — Data Science Gerakan Tanah | Buku besar kajian, kategori rekomendasi, pencarian |
| D — Produk | Halaman web, uji pengguna, video |

Penggunaan asisten AI dicatat di [AI_USAGE.md](AI_USAGE.md).
