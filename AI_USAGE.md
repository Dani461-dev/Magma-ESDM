# AI Usage — Lensa MAGMA

Setiap anggota mencatat penggunaan asisten AI dan harus bisa menjelaskan kodenya.
Asisten AI tidak pernah menghasilkan atau mengubah status/rekomendasi kebencanaan;
semua teks dari MAGMA ditampilkan verbatim.

## Peran A — Backend & Infrastruktur
- Alat: opencode (model taek/9router/taek).
- Bantuan: menyusun struktur gateway (token tunggal, throttle, kuota), skema SQLite,
  tabel domain (rekomendasi_versi, kajian, desa, fasilitas, area_cache, kesesuaian),
  endpoint API Lensa, proxy WMS, mode beku, skrip data (pull/snapshot/OSM/check-deploy),
  konfigurasi Docker/Caddy/CI/gitleaks, dan tes.
- Ditinjau & diuji: `pytest` (23 tes), uvicorn, endpoint diuji terhadap data MAGMA asli.
- Tidak ada rahasia yang ditulis ke kode; kredensial hanya di `.env` (gitignored).

## Peran B — Data Science Gunung Api

| Asisten | Dipakai untuk | Ditinjau oleh manusia? |
|---|---|---|
| Claude (Claude Code, model Opus) | Menulis `lensa/gateway.py` (versi sementara), `gunungapi/*.py`, `tests/*`, `docs/EVALUATION.md`, `docs/SCHEMA_PROPOSAL.md` | Perlu: anggota B membaca dan bisa menjelaskan setiap modul |
| Claude | **Melabeli 150 kalimat gempa** (`data/labels/label_*.tsv`) dengan membaca kalimat mentah tanpa melihat keluaran parser | Ditinjau manusia: 30 dari 150 label acak, 30 setuju, 0 tidak (12 Des 2026; `docs/EVALUATION.md` §4). 120 label lain belum ditinjau |
| Claude | **Melabeli bentuk, makna, dan sasaran jarak** untuk 32 teks pengembangan dan 24 teks uji gunung baru (`data/labels/konteks_v2_*.tsv`); teks uji ditarik dan dilabeli sebelum ekstraktor v2 ditulis. Label Merapi mengikuti tinjauan manusia | Perlu: tinjau label N12 (radius atau sektoral?) dan semua label sektor/sungai yang belum berlabel |
| Claude | Menulis aturan pembacaan wilayah dari judul kajian dan pemotongan bagian rekomendasi dari deskripsi (`gerakantanah/kajian.py`) | Perlu: periksa acak 20 kajian (wilayah dan potongan rekomendasi) terhadap halaman MAGMA |
| Claude | Menulis teks penjelasan istilah gempa (`gunungapi/glosarium.py`), karena glosarium MAGMA tidak dapat diakses (404) | Perlu: verifikasi ke PVMBG atau sumber resmi sebelum demo; label "perlu verifikasi" tetap ditampilkan sampai saat itu |

Yang **tidak** dilakukan AI di produk: AI tidak dipakai saat aplikasi berjalan. Tidak ada LLM yang meringkas, menulis ulang, atau menafsirkan rekomendasi maupun status.

## Integrasi dan penyempurnaan akhir (12–13 Des 2026)

Asisten: Claude (Claude Code, model Opus), dipakai lewat ekstensi VS Code. Setiap perubahan dijalankan dengan `pytest`, `tsc`, build Vite, dan pemeriksa kata terlarang, lalu halaman yang berubah dibuka di browser dan dicek lewat tangkapan layar.

| Dipakai untuk | Berkas utama | Ditinjau oleh manusia? |
|---|---|---|
| Audit kesesuaian aplikasi dengan panduan proyek dan peraturan lomba, serta audit kemudahan baca untuk masyarakat umum | (laporan di percakapan, bukan berkas) | Ya: daftar perbaikan dipilih oleh anggota tim |
| Mengisi tabel kajian, desa, dan fasilitas dari arsip data tim saat backend start | `backend/app/services/impor_snapshot.py`, `backend/scripts/import_snapshot.py` | Perlu: anggota A membaca dan bisa menjelaskan |
| Menggabungkan arsip versi rekomendasi dengan laporan terbaru (Apa yang Berubah, Lembar Perubahan, feed Atom) | `backend/app/services/riwayat.py`, `routers/volcanoes.py`, `routers/lembar.py`, `routers/feed.py` | Perlu: anggota A/B membaca dan bisa menjelaskan |
| Kajian per kabupaten, pencarian desa per kata, zona resmi per fasilitas, CSV fasilitas | `services/kajian.py`, `db.py`, `services/fasilitas.py`, `routers/kajian.py`, `routers/fasilitas.py` | Perlu |
| Proxy foto pengamatan PVMBG dan foto ilustrasi Wikimedia Commons (lisensi dicek satu per satu) | `routers/foto.py`, `frontend/public/foto/`, `components/FotoGunung.tsx`, `lib/fotoGunung.ts`, `docs/DATA.md` | Perlu: cek ulang daftar kredit foto |
| Tes: riwayat versi, proxy foto, mode status live/cache/beku | `backend/tests/test_riwayat_kajian.py`, `test_foto_proxy.py`, `test_status_beku.py` | Perlu |
| Frontend: cari desa, satu teks di Cek SOP, penggantian istilah teknis dengan bahasa sederhana, urutan daftar gunung, halaman Status Sistem, peta dasar OpenStreetMap | `frontend/src/pages/*`, `frontend/src/components/*` | Perlu: anggota D1/D2 membaca dan bisa menjelaskan |
| Menyambungkan embedding e5 tim data ke kasus serupa (tetangga dihitung sekali, server tanpa model), tombol Bagikan ke WhatsApp, urutan menu, naskah uji pengguna, jalur adopsi di README | `backend/scripts/bangun_kasus_mirip.py`, `backend/app/kasus_mirip_e5.json`, `services/kajian.py`, `components/BagikanWhatsApp.tsx`, `docs/UJI_PENGGUNA.md` | Perlu; hasil uji pengguna harus dari orang sungguhan |
| Deploy: compose produksi, izin GPS di Caddy | `docker-compose.prod.yml`, `frontend/Caddyfile`, `Caddyfile`, `README.md` | Perlu: diuji di server |
| Pemindaian dependensi, perbaikan versi FastAPI/Starlette, daftar komponen dan lisensi | `requirements.txt`, `backend/requirements.txt`, `docs/AUDIT_DEPENDENSI.md`, `docs/KOMPONEN.md` | Perlu |

Claude tidak menulis, meringkas, atau mengubah teks status maupun rekomendasi PVMBG. Semua teks itu tetap diambil dari API MAGMA dan dikutip apa adanya.

## Peran D1 — Frontend Engineer
- (diisi D1)

## Peran D2 — UI/UX Designer & Riset
- (diisi D2)
