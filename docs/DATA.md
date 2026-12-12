# Sumber Data & Lisensi

| Sumber | Dipakai untuk | Lisensi / atribusi | Catatan |
|---|---|---|---|
| **MAGMA Indonesia, PVMBG** (`vsi.esdm.go.id/data`) | Status, VAR, gerakan tanah, gempa-tsunami, wilayah, dasbor, CAP | Data resmi PVMBG; sumber ditampilkan di setiap layar | Komponen utama |
| **MAGMA WMS publik** (`pmbgi:*`) | Zona rekomendasi, KRB, ZKGT, prakiraan gerakan tanah | MAGMA Indonesia, PVMBG | Ditampilkan apa adanya, cache harian |
| **Kemendagri (gazetir desa)** | Pencarian desa | Perlu verifikasi lisensi; **tidak dibundel** | Impor via `scripts/import_desa.py` |
| **OpenStreetMap** | Fasilitas penting, titik kumpul, peta dasar | © OpenStreetMap contributors — **ODbL** | Disimpan terpisah (`backend/data/osm/`), label "mungkin tidak lengkap" |

## Aturan yang dijaga
- Data potensi/kerentanan (KRB, ZKGT, prakiraan) **tidak** dimodelkan ulang; hanya dibaca & ditampilkan.
- Status/tingkat aktivitas/rekomendasi ditampilkan **verbatim** dari MAGMA.
- Informasi turunan Lensa (ekstraksi, diff, kategori, kasus mirip, jarak) diberi label turunan.
- Data OSM (ODbL) disimpan dalam file/tabel terpisah dari data MAGMA.
- Lensa tidak menerbitkan ulang CAP dan tidak menarik tile WMS secara massal.

## Tabel lokal utama
`responses` (cache mentah + waktu ambil), `rekomendasi_versi`/`rekomendasi_field`,
`kajian`, `desa`, `fasilitas`, `area_cache`, `kesesuaian`.
Snapshot bebas kredensial: `backend/data/snapshot.sqlite`.
