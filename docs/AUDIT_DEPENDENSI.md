# Hasil Pemindaian Kerentanan Dependensi

Memenuhi Ketentuan Teknis §7 butir 2. Pemindaian dijalankan 13 Desember 2026.

## Ringkasan

| Bagian | Alat | Hasil |
|---|---|---|
| Backend yang dijalankan (`backend/requirements.txt`) | pip-audit 2.10.1 | Tidak ada kerentanan |
| Modul data `lensa` (`requirements.txt`) | pip-audit 2.10.1 | Tidak ada kerentanan (setelah perbaikan di bawah) |
| Frontend, paket yang ikut ke aplikasi | npm audit (`--omit=dev`) | 0 kerentanan |
| Frontend, termasuk alat build | npm audit | 1 paket berisiko tinggi (`tar`), hanya di alat build Android; lihat di bawah |

## Perbaikan yang sudah dilakukan

Pemindaian pertama menemukan **Starlette 0.41.3** (terpasang lewat FastAPI 0.115.6 di `requirements.txt`) dengan 6 kerentanan: PYSEC-2026-248, PYSEC-2026-249, PYSEC-2026-1941, PYSEC-2026-1942, PYSEC-2026-2280, PYSEC-2026-2281.

- `requirements.txt`: FastAPI dinaikkan ke 0.168.0 dan Starlette dipin ke 1.10.0 (bersama httpx 0.29.0, uvicorn 0.56.0, pydantic 2.14.4, python-dotenv 1.2.4).
- `backend/requirements.txt`: ditambah batas bawah `fastapi>=0.168` dan `starlette>=1.3.1` supaya versi rentan tidak bisa terpasang.
- Diuji ulang dengan versi baru: 55 tes backend dan 409 tes modul `lensa` lolos.

## Risiko yang diterima: `tar` 7.5.24 di alat build Android

- Asal: `@capacitor/cli` 9.1.1 (devDependency), yang mengunci `tar` ke `^7.5.3`. Perbaikan baru ada di `tar` 8.0.2 ke atas, sehingga `npm audit fix` tidak bisa memperbaikinya tanpa memaksa versi yang tidak didukung Capacitor.
- Dampak: `tar` hanya dipakai Capacitor CLI di komputer pengembang saat membangun aplikasi Android/iOS. Paket ini tidak ikut ke berkas web yang disajikan Caddy dan tidak berjalan di server (`npm audit --omit=dev`: 0 kerentanan).
- Tindak lanjut: perbarui `@capacitor/cli` begitu versinya memakai `tar` 8.

## Keluaran asli

### pip-audit -r backend/requirements.txt

```
No known vulnerabilities found
```

### pip-audit -r requirements.txt (setelah perbaikan)

```
No known vulnerabilities found
```

### npm audit --omit=dev (frontend)

```
found 0 vulnerabilities
```

### npm audit (frontend, termasuk alat build; dipotong, teks dalam kurung adalah keterangan kami)

```
# npm audit report

tar  <=8.0.1
... (22 catatan GHSA untuk node-tar, daftar lengkap: jalankan `npm audit` di folder frontend)
fix available via `npm audit fix` (tidak berlaku: butuh tar 8, ditolak oleh @capacitor/cli 9.1.1)
node_modules/tar

1 high severity vulnerability
```

## Cara mengulang

```
pip install pip-audit
pip-audit -r backend/requirements.txt
pip-audit -r requirements.txt
cd frontend && npm audit --omit=dev && npm audit
```

CI (`.github/workflows/ci.yml`) juga menjalankan `pip-audit` dan `npm audit --omit=dev` di setiap push.
