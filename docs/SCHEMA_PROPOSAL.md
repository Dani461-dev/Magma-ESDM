# Usulan Field Terstruktur untuk MAGMA API (Gunung Api)

**Untuk:** tim pengelola MAGMA API, PVMBG – Badan Geologi
**Dari:** tim Lensa MAGMA (MAGMA API Hackathon 2026)
**Dasar:** pengalaman memakai MAGMA OPEN API v2 pada 11–13 Desember 2026. Ini mencakup arsip laporan aktivitas (VAR) Semeru, Guntur, dan Papandayan serta 150 kalimat gempa berlabel dari 6 gunung.

Usulan ini bersifat **tambahan**. Semua field yang ada sekarang tetap dipertahankan supaya aplikasi pengguna API tidak rusak.

---

## 1. Ringkasan

| # | Usulan | Masalah yang diselesaikan | Prioritas |
|---|---|---|---|
| 1 | `gempa.terstruktur[]` di samping `gempa.deskripsi[]` | Angka gempa saat ini hanya ada di dalam kalimat; setiap pengguna API harus menulis parser sendiri | Tinggi |
| 2 | `status_berlaku_sejak` + endpoint riwayat status | Tanggal mulai berlakunya status saat ini tidak tersedia di API | Tinggi |
| 3 | `periode` terstruktur pada VAR | Periode 6 jam / 24 jam hanya ada di teks `share.description` | Sedang |
| 4 | `rekomendasi_versi` + butir terstruktur | Perubahan rekomendasi (radius, sektor, sungai) harus dideteksi dengan membandingkan teks | Sedang |
| 5 | Perbaikan kecil konsistensi | Lihat bagian 6 | Rendah |

## 2. Gempa terstruktur

**Sekarang:**
```json
"gempa": {
  "deskripsi": [
    "29 kali gempa Letusan/Erupsi dengan amplitudo 11.0-25.0 mm, dan lama gempa 64.0-137.0 detik. "
  ]
}
```

**Usulan (tambahan):**
```json
"gempa": {
  "deskripsi": ["... tetap ..."],
  "terstruktur": [
    {
      "jenis_kode": "LET",
      "jenis_nama": "Letusan/Erupsi",
      "jumlah": 29,
      "amplitudo_min_mm": 11.0,
      "amplitudo_max_mm": 25.0,
      "amplitudo_dominan_mm": null,
      "sp_min_detik": null,
      "sp_max_detik": null,
      "durasi_min_detik": 64.0,
      "durasi_max_detik": 137.0
    }
  ]
}
```

Data ini kemungkinan sudah tersimpan terstruktur di basis data MAGMA, karena kalimatnya tampak dibuat dari template. Dari 1.104 kalimat unik pada sampel 2016–2026, semuanya mengikuti beberapa pola tetap. Membuka field ini akan:
- menghapus kebutuhan parser di sisi pengguna API, beserta risiko salah bacanya;
- memungkinkan grafik dan statistik yang konsisten di semua aplikasi turunan.

Temuan dari sampel yang mendukung usulan ini:
- Amplitudo kadang kosong di kalimat, misalnya `"dengan amplitudo  mm"` (3 dari 150 kalimat berlabel, semuanya dari Papandayan 2025). Di field terstruktur, nilai seperti ini cukup ditulis `null`.
- Ada nilai yang tampaknya salah ketik di sumber, misalnya S-P 140,0 detik dengan lama gempa 10,8 detik (Sinabung 2017). Validasi di sisi input akan lebih mudah kalau datanya terstruktur.
- Jenis "Terasa" kadang membawa skala MMI di dalam nama jenis (`"gempa Terasa, skala MMI III"`). Usulan: `"skala_mmi": "III"` sebagai field tersendiri.

## 3. Status dan tanggal berlaku

**Sekarang:**
- `/volcano/list` → `ga_status` (angka) dan `since.date`.
- `/volcano/list/status-date` → `daftar_gunungapi[].date`.

Pada data 11 Des 2026, kedua tanggal itu berisi **tanggal laporan terakhir**, bukan tanggal status mulai berlaku. Contohnya Semeru `since = 2026-12-11`. Hari ini tanggal mulai berlaku hanya bisa diturunkan dengan menelusuri arsip VAR sampai `gunung_api.status` berubah, dan itu butuh ratusan panggilan untuk satu gunung.

**Usulan:**
```json
{
  "ga_code": "SMR",
  "status_level": 3,
  "status_teks": "Level III (Siaga)",
  "status_berlaku_sejak": "2026-xx-xxTHH:MM:SS+07:00",
  "status_dokumen_url": "https://vsi.esdm.go.id/press-release/..."
}
```
dan endpoint baru `GET /api/v2/volcano/{code}/status-history` → daftar `{level, teks, berlaku_sejak, berakhir, dokumen_url}`.

## 4. Periode laporan

Saat ini periode laporan, misalnya "Laporan 6 Jam ... pukul 12:00-18:00 WIB", hanya ada di `share.description`. Selain itu, laporan 24 jam memakai `noticenumber` berakhiran `2400`, sehingga urutannya sebagai teks tidak sama dengan urutan waktu.

**Usulan:** `"periode": {"jenis": "6 jam", "mulai": "2026-12-11T12:00:00+07:00", "selesai": "2026-12-11T18:00:00+07:00"}`.

## 5. Rekomendasi berversi

Rekomendasi Semeru berubah dari waktu ke waktu: radius, sektor, jarak sektoral, dan sungai yang disebut. Saat ini setiap laporan membawa teks lengkapnya, sehingga pengguna harus membandingkan teks untuk tahu kapan rekomendasi berubah.

Di arsip Semeru sejak Juni 2024 kami menemukan 10 teks rekomendasi unik. Antara Juli 2024 dan Februari 2025, laporan harian berstatus Level 2 **berganti-ganti setiap 1–2 hari** antara teks jarak 3/8 km dan teks jarak 13/17/5 km. Dengan `versi_id` dan `berlaku_sejak` resmi, pengguna API bisa tahu teks mana yang dimaksud berlaku.

**Usulan:**
```json
"rekomendasi": "... teks tetap ...",
"rekomendasi_meta": {
  "versi_id": "SMR-2026-07",
  "berlaku_sejak": "2026-..",
  "butir": [
    {"no": 1, "teks": "...", "radius_km": null, "sektor": "tenggara",
     "jarak_sektoral_km": 13, "sungai": ["Besuk Kobokan"], "sempadan_m": 500},
    {"no": 2, "teks": "...", "radius_km": 5}
  ]
}
```

## 6. Perbaikan kecil yang ditemukan

| Temuan | Contoh | Usulan |
|---|---|---|
| `var/filter` menolak `end_date` = hari ini | HTTP 422 `"Date must be before today"`; dokumentasi menyebut "≤ hari ini" | Samakan dokumentasi atau izinkan hari ini |
| URL VAR berulang | `.../var/SMR/SMR/202612111200` | Perbaiki pembentukan URL |
| Format `local_time` | `"12-21-00"` (detail gerakan tanah) | `"12:21:00"` |
| `updated_at` berupa kalimat | `"Diperbarui pada tanggal 25 November 2026, pukul 13:27:02 WIB"` | ISO 8601, kalimat dipindah ke field lain |
| Butir rekomendasi gerakan tanah berisi potongan HTML | `"<p><strong>Kesimpulan</strong></p>"`, `"<ul>"` | Teks polos per butir |
| Glosarium tidak dapat diakses lewat API | `magma.esdm.go.id/glossary` → 404 | Endpoint `/api/v2/glossary` |
| Cakupan arsip VAR tidak terdokumentasi | Sampel acak 2015 kosong untuk 6 gunung; kebanyakan gunung mulai 2018–2021 | Cantumkan tanggal laporan tertua per gunung di `/volcano/list` |
| Kolom wilayah kajian gerakan tanah kosong | 176 dari 214 kajian tanpa provinsi/kabupaten; filter kabupaten untuk Garut hanya mengembalikan 5 dari 18 kajian | Isi kode wilayah (Kemendagri) di setiap kajian |
| Koordinat kajian berupa pengisi atau salah | 16 kajian `0.0, 0.0`; 2 kajian Pidie Jaya dengan bujur 47–48° | `null` bila tidak ada; validasi rentang saat input |
| Rekomendasi kajian tertanam di deskripsi | 174 dari 214 kajian punya `rekomendasi: []`, padahal rekomendasinya ada di dalam deskripsi HTML | Isi field `rekomendasi` per butir untuk semua kajian |
| Jenis kajian tidak ada sebagai field | Kajian lahan relokasi (34) hanya bisa dikenali dari judul | Field `jenis_kajian`: kejadian / lahan relokasi / tanggapan data sekunder |
| Konteks jarak rekomendasi gunung api hanya dalam kalimat | "sejauh 13 km" (sektoral) vs "radius 5 km" vs "hingga jarak 17 km" | `zona_rekomendasi: [{jarak_km, jenis: radius/sektoral/sempadan_sungai, sektor}]` |

---
*Dokumen ini disusun oleh pengguna API dan bukan dokumen resmi PVMBG.*
