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

## Peran D1 — Frontend Engineer
- (diisi D1)

## Peran D2 — UI/UX Designer & Riset
- (diisi D2)
