# Penggunaan Asisten AI

Setiap peran mencatat asisten AI yang dipakai dan kegunaannya. Semua kode yang dibuat dengan bantuan AI tetap harus bisa dijelaskan oleh pemegang peran saat presentasi final.

## B — Data Science Gunung Api

| Asisten | Dipakai untuk | Ditinjau oleh manusia? |
|---|---|---|
| Claude (Claude Code, model Opus) | Menulis `lensa/gateway.py` (versi sementara), `gunungapi/*.py`, `tests/*`, `docs/EVALUATION.md`, `docs/SCHEMA_PROPOSAL.md` | Perlu: anggota B membaca dan bisa menjelaskan setiap modul |
| Claude | **Melabeli 150 kalimat gempa** (`data/labels/label_*.tsv`) dengan membaca kalimat mentah tanpa melihat keluaran parser | Perlu: tinjau ulang minimal 30 label acak; catat ketidaksepakatan di `docs/EVALUATION.md` §4 |
| Claude | Menulis teks penjelasan istilah gempa (`gunungapi/glosarium.py`), karena glosarium MAGMA tidak dapat diakses (404) | Perlu: verifikasi ke PVMBG atau sumber resmi sebelum demo; label "perlu verifikasi" tetap ditampilkan sampai saat itu |

Yang **tidak** dilakukan AI di produk: AI tidak dipakai saat aplikasi berjalan. Tidak ada LLM yang meringkas, menulis ulang, atau menafsirkan rekomendasi maupun status.
