# Penggunaan Asisten AI

Setiap peran mencatat asisten AI yang dipakai dan kegunaannya. Semua kode yang dibuat dengan bantuan AI tetap harus bisa dijelaskan oleh pemegang peran saat presentasi final.

## B — Data Science Gunung Api

| Asisten | Dipakai untuk | Ditinjau oleh manusia? |
|---|---|---|
| Claude (Claude Code, model Opus) | Menulis `lensa/gateway.py` (versi sementara), `gunungapi/*.py`, `tests/*`, `docs/EVALUATION.md`, `docs/SCHEMA_PROPOSAL.md` | Perlu: anggota B membaca dan bisa menjelaskan setiap modul |
| Claude | **Melabeli 150 kalimat gempa** (`data/labels/label_*.tsv`) dengan membaca kalimat mentah tanpa melihat keluaran parser | Perlu: tinjau ulang minimal 30 label acak; catat ketidaksepakatan di `docs/EVALUATION.md` §4 |
| Claude | **Melabeli konteks jarak dan sasaran** untuk 32 teks rekomendasi (`data/labels/konteks_*.tsv`), ditulis dan dibekukan sebelum ekstraktor dibuat | Perlu: tinjau terutama batas `sektoral` vs `jangkauan_bahaya` (Merapi R08, R11, R12) |
| Claude | Menulis aturan pembacaan wilayah dari judul kajian dan pemotongan bagian rekomendasi dari deskripsi (`gerakantanah/kajian.py`) | Perlu: periksa acak 20 kajian (wilayah dan potongan rekomendasi) terhadap halaman MAGMA |
| Claude | Menulis teks penjelasan istilah gempa (`gunungapi/glosarium.py`), karena glosarium MAGMA tidak dapat diakses (404) | Perlu: verifikasi ke PVMBG atau sumber resmi sebelum demo; label "perlu verifikasi" tetap ditampilkan sampai saat itu |

Yang **tidak** dilakukan AI di produk: AI tidak dipakai saat aplikasi berjalan. Tidak ada LLM yang meringkas, menulis ulang, atau menafsirkan rekomendasi maupun status.
