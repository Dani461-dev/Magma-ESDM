# Penggunaan Asisten AI

Setiap peran mencatat asisten AI yang dipakai dan kegunaannya. Semua kode yang dibuat dengan bantuan AI tetap harus bisa dijelaskan oleh pemegang peran saat presentasi final.

## B — Data Science Gunung Api

| Asisten | Dipakai untuk | Ditinjau oleh manusia? |
|---|---|---|
| Claude (Claude Code, model Opus) | Menulis `lensa/gateway.py` (versi sementara), `gunungapi/*.py`, `tests/*`, `docs/EVALUATION.md`, `docs/SCHEMA_PROPOSAL.md` | Perlu: anggota B membaca dan bisa menjelaskan setiap modul |
| Claude | **Melabeli 150 kalimat gempa** (`data/labels/label_*.tsv`) dengan membaca kalimat mentah tanpa melihat keluaran parser | Ditinjau manusia: 30 dari 150 label acak, 30 setuju, 0 tidak (12 Des 2026; `docs/EVALUATION.md` §4). 120 label lain belum ditinjau |
| Claude | **Melabeli bentuk, makna, dan sasaran jarak** untuk 32 teks pengembangan dan 24 teks uji gunung baru (`data/labels/konteks_v2_*.tsv`); teks uji ditarik dan dilabeli sebelum ekstraktor v2 ditulis. Label Merapi mengikuti tinjauan manusia | Perlu: tinjau label N12 (radius atau sektoral?) dan semua label sektor/sungai yang belum berlabel |
| Claude | Menulis aturan pembacaan wilayah dari judul kajian dan pemotongan bagian rekomendasi dari deskripsi (`gerakantanah/kajian.py`) | Perlu: periksa acak 20 kajian (wilayah dan potongan rekomendasi) terhadap halaman MAGMA |
| Claude | Menulis teks penjelasan istilah gempa (`gunungapi/glosarium.py`), karena glosarium MAGMA tidak dapat diakses (404) | Perlu: verifikasi ke PVMBG atau sumber resmi sebelum demo; label "perlu verifikasi" tetap ditampilkan sampai saat itu |

Yang **tidak** dilakukan AI di produk: AI tidak dipakai saat aplikasi berjalan. Tidak ada LLM yang meringkas, menulis ulang, atau menafsirkan rekomendasi maupun status.
