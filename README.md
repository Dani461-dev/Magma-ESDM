# Lensa MAGMA

**Rekomendasi resmi PVMBG, lebih mudah dipakai.**

Lensa MAGMA mengambil status, laporan, rekomendasi, dan kajian dari MAGMA Indonesia (PVMBG), lalu membantu warga, perangkat desa, BPBD, dan pengelola jalur pendakian menjawab tiga pertanyaan yang sulit dijawab dari teks panjang:

1. **Apa yang berubah** dari rekomendasi sebuah gunung api, dan sejak kapan?
2. **Apa yang berlaku di sekitar desa saya**: zona resmi, kajian gerakan tanah, rekomendasi gunung terdekat?
3. **Bagaimana membawanya ke warga**: satu lembar yang bisa dicetak, ditempel, dibacakan, atau dibagikan.

Teks resmi PVMBG selalu dikutip apa adanya. Lensa tidak membuat status, tidak memprediksi, dan tidak menyatakan sebuah tempat aman atau tidak aman.

> Lensa MAGMA **bukan kanal peringatan resmi PVMBG**. Untuk informasi terkini dan keputusan darurat, rujuk [magma.esdm.go.id](https://magma.esdm.go.id).

| | |
|---|---|
| Aplikasi (demo) | [lensa-magma.up.railway.app](https://lensa-magma.up.railway.app/) |
| Video demo | _diisi setelah video diunggah_ |
| Kode sumber | [github.com/Dani461-dev/Magma-ESDM](https://github.com/Dani461-dev/Magma-ESDM) |
| Kompetisi | MAGMA API Hackathon 2026, PVMBG – Badan Geologi |

---

## Masalah yang diselesaikan

PVMBG sudah menerbitkan rekomendasi yang rinci. Kesulitannya muncul setelah rekomendasi itu terbit:

| Kejadian nyata | Masalahnya |
|---|---|
| **Marapi 2023**: larangan 3 km tidak masuk SOP pendakian | Rekomendasi berubah, tetapi pengelola jalur tidak tahu bahwa angkanya sudah berganti |
| **Raung 2015**: rekomendasi 3 km, rencana daerah 20 km | Angka resmi dan rencana di lapangan tidak pernah dibandingkan |
| **Garut, Cianjur, Bandung Barat**: pemda kehilangan jejak kajian | Kajian gerakan tanah tersimpan sebagai laporan panjang yang sulit ditemukan lagi, termasuk kajian lahan relokasi |

Akibatnya, keputusan di lapangan (SOP pendakian, lokasi relokasi, materi sosialisasi desa) bisa memakai informasi lama.

## Fitur utama

| Fitur | Untuk siapa | Isinya |
|---|---|---|
| **Apa yang Berubah** | Warga, pengelola jalur | Kapan rekomendasi sebuah gunung berubah, dalam satu kalimat ("Jarak 3 km menjadi 2,5 km"), plus teks resmi PVMBG. Riwayat dari 2020 untuk gunung yang arsipnya tersedia |
| **Cek SOP** | Pengelola pendakian, BPBD | Masukkan gunung dan tanggal SOP disahkan: Lensa menunjukkan rekomendasi yang berlaku saat itu, yang berlaku sekarang, dan apa yang berubah di antaranya |
| **Gerakan Tanah** | BPBD, perangkat desa | Cari desa → peta pindah ke desa itu → zona kerentanan dan prakiraan bulan ini dari peta resmi PVMBG → kajian PVMBG di sekitarnya, dengan tanda **kajian lahan relokasi** dan **kasus serupa** dari daerah lain |
| **Lembar Desa / Lembar Perubahan** | Perangkat desa, Destana | Satu halaman A4 untuk ditempel atau dibacakan: tanggal cetak, QR ke versi terkini, sumber, dan keterangan "bukan kanal peringatan resmi". Bisa diunduh sebagai CSV daftar fasilitas, atau dibagikan lewat tombol WhatsApp |
| **Gunung Api & Ringkasan** | Umum | Status 69 gunung api, diurutkan dari level tertinggi, dengan laporan harian dan foto |
| **Peta & Cek Titik** | Umum | Zona resmi PVMBG di satu titik, fasilitas penting (OpenStreetMap), tanpa rute evakuasi |
| **Feed dan API** | Sistem lain | Atom feed perubahan rekomendasi dan `terkini.json` per gunung, supaya SOP atau aplikasi lain bisa berlangganan |
| **Status Sistem** | Juri, pengembang | Uji kesesuaian: status yang tampil dibandingkan dengan MAGMA, gunung per gunung (saat ini 69/69 cocok) |

## Cara kerja

```
MAGMA API ──► Backend Lensa (FastAPI)            ──► Frontend (React)
              • satu token, 1 login/jam               • hanya memanggil API Lensa
              • batas 40 permintaan/menit             • tidak memegang kredensial
              • cache + waktu ambil                   • label sumber, waktu, disclaimer
              • daftar endpoint yang diizinkan
                      │
        arsip versi rekomendasi + kajian + desa (SQLite, dari tim data)
```

Aturan yang dijaga di kode dan diuji otomatis:

- **Status hanya dari MAGMA.** Kalau status tidak bisa diverifikasi (data lebih dari 15 menit, atau API tidak terjangkau), status disembunyikan dan muncul "tidak dapat diverifikasi". Kalau akses API kompetisi berakhir, aplikasi masuk **mode beku**: menampilkan data terakhir dengan banner tanggal, bukan sebagai kondisi terkini.
- **Teks PVMBG tidak diubah.** Kalimat ringkasan perubahan, kasus serupa, dan jarak yang dibaca otomatis selalu diberi label *"Informasi turunan Lensa, bukan informasi resmi PVMBG"*.
- **Tanpa penilaian.** Teks buatan Lensa tidak memakai kata seperti "aman", "berisiko", atau "prediksi". Pemeriksa kata terlarang berjalan di CI.
- **Lokasi pengguna tidak disimpan.** Koordinat dikirim lewat badan permintaan (POST), tidak masuk URL, log, database, maupun penyimpanan browser.
- **Fasilitas dan titik kumpul** berlabel "OpenStreetMap, mungkin tidak lengkap, belum tentu ditetapkan BPBD".

## Pemanfaatan API MAGMA

| Endpoint MAGMA | Dipakai untuk |
|---|---|
| `POST /api/login/stakeholder` | Satu token, dipakai ulang (maksimal 1 login per jam) |
| `GET /api/v2/volcano/list`, `/list/status-date` | Daftar dan status resmi 69 gunung api |
| `GET /api/v2/volcano/var/...` | Laporan aktivitas: rekomendasi terbaru dan riwayat teks |
| `GET /api/v2/ground-movement`, `/{id}` | 214 kajian gerakan tanah beserta detail dan lokasi |
| `GET /api/v2/area/...` | Kode wilayah untuk pencocokan kabupaten |
| `GET /api/public/geohazard/map-layer/wms` | Zona resmi di satu titik (GetFeatureInfo), legenda, dan lapisan peta |
| `GET /api/public/geohazard/my-location` | Cek titik: kawasan rawan dan zona |
| `GET /api/public/cap/...` | Deteksi laporan letusan baru |

Semua panggilan dari sisi server. Detail: [docs/ENDPOINTS.md](docs/ENDPOINTS.md). Temuan dan usulan field terstruktur untuk PVMBG: [docs/SCHEMA_PROPOSAL.md](docs/SCHEMA_PROPOSAL.md).

## Seberapa dapat dipercaya

Angka di bawah dari uji tim data (set uji dibekukan dengan hash sebelum parser dijalankan). Batasannya ada di [docs/EVALUATION.md](docs/EVALUATION.md).

| Yang diuji | Hasil |
|---|---|
| Status tampil vs MAGMA | 69 dari 69 cocok (halaman Status Sistem) |
| Parser angka gempa di laporan | 100 dari 100 kalimat uji benar |
| Pembaca jarak dan arah di rekomendasi | 16 dari 17 teks uji tepat; 32 dari 32 butir bentuk dan makna benar di uji beku |
| Kasus serupa (BM25 vs model e5) | Presisi@3: 0,69 vs 0,76 pada 15 kueri; selang kepercayaan tumpang tindih, jadi **tidak disebut lebih akurat**. Aplikasi memakai e5 untuk 115 kajian yang punya uraian kejadian, sisanya pencocokan kata |
| Titik acuan desa | 255 dari 442 desa Garut punya titik; desa lain ditandai "belum tersedia", tidak ditebak |

**Batasan yang jujur**

- Belum ada uji dengan pengguna sasaran. Naskah uji dan lembar hasil ada di [docs/UJI_PENGGUNA.md](docs/UJI_PENGGUNA.md); hasilnya akan ditulis di sini setelah ada.
- Kalimat ringkasan perubahan ("Jarak 3 km menjadi 2,5 km") dibaca otomatis dari teks dan bisa keliru; teks resmi selalu ada di sebelahnya.
- Riwayat panjang tersedia untuk gunung yang arsipnya sudah dikumpulkan; gunung lain hanya 30 hari terakhir, dan halaman menyebutnya.
- Ketiadaan kajian atau zona di Lensa **tidak berarti tidak ada bahaya**.
- Penjelasan istilah gempa ditulis tim dan belum berupa kutipan glosarium resmi.

## Dampak terhadap ketangguhan masyarakat

```
Rekomendasi dan zona resmi PVMBG (teks panjang, tersebar, mudah terlupa)
        ▼
Lensa: jejak perubahan · Cek SOP · zona resmi di satu titik · kajian sekitar · Lembar Desa
        ├─► BPBD / pemda ────────► keputusan relokasi ke lahan yang sudah dikaji
        ├─► pengelola wisata ────► SOP memuat larangan PVMBG terbaru
        └─► perangkat desa ──────► lembar dibacakan dan ditempel di balai desa
        ▼
Warga calon relokasi, pendaki dan wisatawan, warga bantaran sungai
```

### Jalur adopsi

| Waktu | Langkah |
|---|---|
| 30 hari | Uji coba dengan satu BPBD kabupaten (misalnya Garut, 18 kajian): Lembar Desa dicetak untuk desa yang sedang dikaji relokasinya |
| 60 hari | Pengelola pendakian berlangganan feed Atom atau memakai Cek SOP sebelum memperbarui SOP jalur |
| 90 hari | Usulan ke PVMBG: riwayat versi dan field terstruktur (jarak, sektor, sungai, sasaran) disediakan di API MAGMA sendiri |

### Sengaja tidak dibuat

Rute evakuasi, skor risiko, prediksi, siaran massal ke warga, notifikasi otomatis dari data PVMBG, penyimpanan nomor HP, dan pelacakan lokasi. Cakupan dibuat sempit supaya yang ada bisa dipertanggungjawabkan.

### Ikuti tempat dan Admin BPBD

Warga bisa mengikuti hingga 5 tempat dari Lembar Desa (`/app/ikuti`). Notifikasi hanya dibuat setelah petugas BPBD masuk ke `/app/bpbd` dan menyetujui Lembar Desa tempat itu. Riwayat notifikasi selalu bisa dibaca di aplikasi. Web Push menyusul kalau warga mengizinkannya dan server punya kunci VAPID. Server hanya menyimpan endpoint push dan kode desa, tanpa nama, nomor HP, atau lokasi. **Draf otomatis untuk BPBD.** Saat rekomendasi atau status PVMBG berubah, Lensa menyusun draf berisi kutipan PVMBG apa adanya, teks sebelumnya, ringkasan perubahan, dan usulan desa terdampak (desa dalam radius dari puncak, desa yang diikuti warga di kabupaten yang sama, atau desa yang ditambahkan petugas). Draf masuk ke kotak "Menunggu tinjauan" di `/app/bpbd`. Petugas menulis Catatan BPBD (misalnya titik kumpul yang ditetapkan BPBD, posko, dan nomor kontak), memilih desa, lalu menyetujui. Baru setelah itu pengikut desa tersebut menerima notifikasi, dan laporan publik terbuka di `/app/laporan-bpbd/{id}` dengan tombol "Bagikan ke WhatsApp" untuk grup kepala desa atau rumah sakit. Tidak ada yang terkirim tanpa persetujuan petugas.

**Rencana setelah lomba:** meneruskan laporan yang disetujui ke kanal SMS atau WhatsApp resmi BPBD untuk kepala desa dan fasilitas kesehatan. Ini belum dibangun karena butuh API berbayar, verifikasi nomor, dan pengelolaan data kontak sesuai UU PDP.

**Akun petugas.** Satu akun per pegawai, satu dashboard per instansi (misalnya BPBD Garut). Koordinator instansi menambah, menonaktifkan, dan mereset akun pegawainya dari dashboard; petugas meninjau dan menyetujui laporan. Petugas hanya melihat dan mengirim ke desa di kabupaten instansinya, dan setiap tindakan tercatat atas nama pegawai yang melakukannya. Tidak ada pendaftaran mandiri, supaya tidak ada yang bisa mengaku sebagai BPBD.

Cara menyalakan: buat koordinator pertama dengan `python backend/scripts/buat_akun.py --instansi "BPBD Garut" --kabupaten "Kabupaten Garut" --username nama --nama "Nama Lengkap"`, lalu `python backend/scripts/buat_vapid.py` untuk kunci Web Push dan salin hasilnya ke `.env`.

## Teknologi

| Lapisan | Yang dipakai |
|---|---|
| Backend | Python 3.12, FastAPI, httpx, SQLite |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, Leaflet, Recharts |
| Peta | OpenStreetMap, WMS PVMBG lewat proxy Lensa |
| Data science | Python (parser, ekstraksi, evaluasi); embedding multilingual-e5-small dihitung sekali di luar server |
| Deploy | Docker Compose, Caddy (HTTPS otomatis) |
| Kualitas | pytest (57 tes backend, 409 tes modul data), GitHub Actions, gitleaks, pip-audit, npm audit |

Daftar lengkap komponen (nama, versi, sumber, lisensi): [docs/KOMPONEN.md](docs/KOMPONEN.md). Hasil pemindaian kerentanan: [docs/AUDIT_DEPENDENSI.md](docs/AUDIT_DEPENDENSI.md).

## Menjalankan

**Prasyarat:** Python 3.12, Node.js 20, dan kredensial MAGMA dari panitia (hanya di server, jangan di-commit).

```bash
# 1. Backend
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip
cp .env.example .env                               # isi MAGMA_APP_ID dan MAGMA_SECRET_KEY
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8787 --loop asyncio

# 2. Frontend (terminal lain)
cd frontend
npm install
cp .env.example .env                               # VITE_API_BASE_URL=http://localhost:8787
npm run dev                                        # http://localhost:5173
```

Kajian, desa, dan riwayat versi dibaca dari `data/snapshot.sqlite` (dari tim data; folder `data/` tidak ada di git). Backend mengisinya otomatis saat start; untuk menimpa ulang: `python scripts/import_snapshot.py`.

**Deploy dengan HTTPS**

```bash
cp .env.example .env     # MAGMA_APP_ID, MAGMA_SECRET_KEY, PUBLIC_BASE_URL, SITE_ADDRESS
# salin folder data/ (berisi data/snapshot.sqlite) ke server
docker compose -f docker-compose.prod.yml up -d --build
```

Panduan operasional: [docs/RUNBOOK.md](docs/RUNBOOK.md).

**Uji**

```bash
cd backend && .venv/bin/python -m pytest -q        # tes backend
python -m pytest tests -q                          # tes modul data (dari folder utama)
cd frontend && npm run build && npm run lint
python -m lensa.forbidden_words frontend/src       # pemeriksa kata terlarang
```

## Keamanan dan kepatuhan

- Kredensial hanya di server (variabel lingkungan); `.env.example` tersedia; tidak ada rahasia di kode maupun riwayat git (dipindai gitleaks).
- Frontend hanya memanggil API Lensa; permintaan ke MAGMA dibatasi, di-cache, dan hanya ke endpoint yang diizinkan.
- Semua masukan divalidasi (koordinat, kode gunung, parameter peta); tidak ada fitur unggah berkas. Fungsi admin BPBD wajib login (akun per pegawai, kata sandi ter-hash, sesi berbatas waktu, batas percobaan, batas wilayah per instansi, log audit).
- Setiap tampilan data bencana memuat sumber ("MAGMA Indonesia, PVMBG"), waktu, dan keterangan bukan kanal resmi.
- Aplikasi tidak memakai logo PVMBG, Badan Geologi, atau ESDM.
- Foto gunung dari Wikimedia Commons berlisensi bebas dengan kredit per foto ([docs/DATA.md](docs/DATA.md)); foto pengamatan PVMBG diambil lewat server Lensa dan dicantumkan tanggalnya.
- Detail: [docs/SECURITY.md](docs/SECURITY.md), [docs/compliance.md](docs/compliance.md).

## Penggunaan asisten AI

Asisten AI dipakai selama pengembangan (penulisan kode, pelabelan data uji, audit tampilan) dan dicatat per peran di [AI_USAGE.md](AI_USAGE.md). **AI tidak dipakai saat aplikasi berjalan**: tidak ada model yang meringkas, menulis ulang, atau menafsirkan status maupun rekomendasi.

## Struktur repositori

```
backend/        Backend FastAPI: gerbang API MAGMA, cache, endpoint, skrip, tes
frontend/       Aplikasi web React (+ Capacitor untuk Android/iOS)
lensa/, gunungapi/, gerakantanah/   Modul data science (parser, kajian, evaluasi)
data/           Arsip data tim (tidak di git) dan label evaluasi
docs/           Endpoint, runbook, keamanan, data, evaluasi, komponen, audit, uji pengguna
```

Catatan teknis modul data science: [docs/DATA_SCIENCE.md](docs/DATA_SCIENCE.md).

## Tim

Dibuat untuk MAGMA API Hackathon 2026. Pembagian peran dan penggunaan AI per anggota ada di [AI_USAGE.md](AI_USAGE.md).

**Sumber data:** MAGMA Indonesia, PVMBG – Badan Geologi, melalui MAGMA API (akses hackathon). Data fasilitas © kontributor OpenStreetMap (ODbL).
