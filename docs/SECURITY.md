# SECURITY (Backend)

## Rahasia
- Simpan kredensial hanya di `.env` (di-ignore git). Jangan commit/log/cetak.
- Token MAGMA disimpan lokal di `.token.json` (di-ignore git).
- Jangan kirim kredensial di issue/chat publik.

## Guard & limit
- Login: maks 1 sukses/jam, 3 gagal/jam (lokal) + lock file anti login ganda.
- Throttle MAGMA: 40 req/menit; batas harian internal 4500 (dari 5000).
- Rate limit API Lensa: 429 + `Retry-After`.

## Data & privasi
- Lembar desa: koordinat dipakai untuk hitung respons, **tidak disimpan**.
- Teks PVMBG disimpan verbatim dengan atribusi sumber.
- `catatan_lensa` tidak boleh memuat kata prediksi/penilaian bahaya (cek `lensa/forbidden_words.py`).

## Hardening yang disarankan sebelum deploy publik
- Tambah header keamanan (CSP/HSTS/X-Content-Type-Options) via Caddy/reverse proxy.
- Jalankan gitleaks pre-commit.
- Jalankan `pip-audit` dan simpan SBOM.
- Batasi CORS ke domain frontend produksi.
