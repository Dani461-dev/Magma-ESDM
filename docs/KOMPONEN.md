# Daftar Komponen Perangkat Lunak

Daftar ini memenuhi Peraturan §6 butir 5 dan Ketentuan Teknis §10: nama, versi, sumber, dan lisensi setiap komponen yang menjadi bagian aplikasi atau diperlukan untuk menjalankannya.

- Dibuat 13 Desember 2026 dari paket yang benar-benar terpasang (metadata `importlib.metadata` untuk Python, `package-lock.json` dan `node_modules/*/package.json` untuk frontend), bukan diketik manual.
- Versi Python mengikuti `requirements.txt` (dipin) dan hasil resolusi `backend/requirements.txt` yang sudah diuji (55 tes backend dan 409 tes modul `lensa` lolos).
- Hasil pemindaian kerentanan ada di [AUDIT_DEPENDENSI.md](AUDIT_DEPENDENSI.md). Lisensi data dan foto ada di [DATA.md](DATA.md).

## Catatan lisensi yang perlu diketahui

- **react-leaflet 5.0.0 dan @react-leaflet/core 3.0.0 memakai Hippocratic License 2.1.** Lisensi ini bebas dipakai, diubah, dan disebarkan, tetapi menambahkan syarat etika (hak asasi manusia) sehingga tidak termasuk daftar lisensi yang disetujui Open Source Initiative. Pustaka peta di bawahnya, Leaflet, berlisensi BSD-2-Clause. Pengganti yang sepenuhnya open source: memanggil Leaflet langsung tanpa react-leaflet (dipakai di 3 berkas: `RiskMap.tsx`, `ZonaTitik.tsx`, `Landing.tsx`).
- **certifi (MPL-2.0)** adalah lisensi copyleft lemah per berkas: aman dipakai tanpa mengubah lisensi aplikasi; perubahan pada berkas certifi sendiri harus dibuka.
- Semua komponen lain berlisensi permisif (MIT, BSD, ISC, Apache-2.0, PSF-2.0, 0BSD).

## 1. Backend (Python)

### Dipakai langsung

| Nama | Versi | Lisensi | Sumber |
|---|---|---|---|
| defusedxml | 0.7.1 | PSF-2.0 | https://github.com/tiran/defusedxml |
| fastapi | 0.168.0 | MIT | https://github.com/fastapi/fastapi |
| httpx | 0.29.0 | BSD-3-Clause | https://github.com/encode/httpx |
| numpy | 2.0.2 | BSD | https://numpy.org |
| pydantic | 2.14.4 | MIT | https://github.com/pydantic/pydantic |
| python-dotenv | 1.2.4 | BSD-3-Clause | https://github.com/theskumar/python-dotenv |
| starlette | 1.10.0 | BSD-3-Clause | https://github.com/Kludex/starlette |
| uvicorn | 0.56.0 | BSD-3-Clause | https://uvicorn.dev/ |

### Turunan (dipasang otomatis oleh komponen di atas)

| Nama | Versi | Lisensi | Sumber |
|---|---|---|---|
| annotated-doc | 0.0.7 | MIT | https://github.com/fastapi/annotated-doc |
| annotated-types | 0.8.0 | MIT | https://github.com/annotated-types/annotated-types |
| anyio | 4.16.0 | MIT | https://github.com/agronholm/anyio |
| certifi | 2026.11.20 | MPL-2.0 | https://github.com/certifi/python-certifi |
| click | 8.5.1 | BSD-3-Clause | https://github.com/pallets/click/ |
| h11 | 0.16.0 | MIT | https://github.com/python-hyper/h11 |
| httpcore | 1.0.9 | BSD-3-Clause | https://www.encode.io/httpcore/ |
| httptools | 0.9.0 | MIT | https://github.com/MagicStack/httptools |
| idna | 3.22 | BSD-3-Clause | https://github.com/kjd/idna |
| opentelemetry-api | 1.46.1 | Apache-2.0 | https://github.com/open-telemetry/opentelemetry-python/tree/main/opentelemetry-api |
| pydantic_core | 2.50.5 | MIT | https://github.com/pydantic |
| PyYAML | 6.0.4 | MIT | https://github.com/yaml/pyyaml |
| typing-inspection | 0.4.5 | MIT | https://github.com/pydantic/typing-inspection |
| typing_extensions | 4.16.0 | PSF-2.0 | https://github.com/python/typing_extensions |
| watchfiles | 1.3.0 | MIT | https://github.com/samuelcolvin/watchfiles |
| websockets | 17.4 | BSD-3-Clause | https://github.com/python-websockets/websockets |

### Hanya untuk pengujian (tidak ikut berjalan di server)

| Nama | Versi | Lisensi | Sumber |
|---|---|---|---|
| pytest | 9.2.0 | MIT | https://docs.pytest.org/en/latest/ |
| pytest-asyncio | 1.5.0 | Apache-2.0 | https://github.com/pytest-dev/pytest-asyncio |
| colorama | 0.4.6 | BSD | https://github.com/tartley/colorama |
| iniconfig | 2.3.1 | MIT | https://github.com/pytest-dev/iniconfig |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | https://github.com/pypa/packaging |
| pluggy | 1.7.0 | MIT | https://github.com/pytest-dev/pluggy |
| Pygments | 2.21.0 | BSD-2-Clause | https://pygments.org |

## 2. Frontend (JavaScript)

### Dipakai langsung di aplikasi

| Nama | Versi | Lisensi | Sumber |
|---|---|---|---|
| @capacitor/android | 9.1.1 | MIT | https://github.com/ionic-team/capacitor |
| @capacitor/core | 9.1.1 | MIT | https://github.com/ionic-team/capacitor |
| @capacitor/geolocation | 9.0.0 | MIT | https://github.com/ionic-team/capacitor-geolocation |
| @capacitor/ios | 9.1.1 | MIT | https://github.com/ionic-team/capacitor |
| @tanstack/react-query | 5.108.7 | MIT | https://github.com/TanStack/query |
| @types/qrcode | 1.5.6 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| clsx | 2.1.1 | MIT | https://github.com/lukeed/clsx |
| leaflet | 1.9.4 | BSD-2-Clause | https://github.com/Leaflet/Leaflet |
| lucide-react | 1.91.0 | ISC | https://github.com/lucide-icons/lucide |
| qrcode | 1.5.4 | MIT | https://github.com/soldair/node-qrcode |
| react | 19.3.1 | MIT | https://github.com/react/react |
| react-dom | 19.3.1 | MIT | https://github.com/react/react |
| react-leaflet | 5.0.0 | Hippocratic-2.1 | https://github.com/PaulLeCam/react-leaflet |
| react-router-dom | 7.18.7 | MIT | https://github.com/remix-run/react-router |
| recharts | 3.11.3 | MIT | https://github.com/recharts/recharts |
| tailwind-merge | 3.7.3 | MIT | https://github.com/dcastil/tailwind-merge |

### Alat build dan pengembangan (tidak ikut ke berkas yang disajikan)

| Nama | Versi | Lisensi | Sumber |
|---|---|---|---|
| @capacitor/cli | 9.1.1 | MIT | https://github.com/ionic-team/capacitor |
| @tailwindcss/vite | 4.3.5 | MIT | https://github.com/tailwindlabs/tailwindcss |
| @types/leaflet | 1.9.23 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/node | 26.6.12 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/react | 19.3.3 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/react-dom | 19.3.0 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @vitejs/plugin-react | 6.3.1 | MIT | https://github.com/vitejs/vite-plugin-react |
| oxlint | 1.97.0 | MIT | https://github.com/oxc-project/oxc |
| tailwindcss | 4.3.5 | MIT | https://github.com/tailwindlabs/tailwindcss |
| typescript | 7.0.2 | Apache-2.0 | https://github.com/microsoft/TypeScript |
| vite | 8.4.2 | MIT | https://github.com/vitejs/vite |

### Seluruh paket produksi, termasuk turunan (93 paket)

Ringkasan lisensi: MIT (67), ISC (20), Hippocratic-2.1 (2), BSD-3-Clause (1), BSD-2-Clause (1), 0BSD (1), MIT AND ISC AND BSD-3-Clause (1).

<details><summary>Daftar lengkap</summary>

| Nama | Versi | Lisensi | Sumber |
|---|---|---|---|
| @capacitor/android | 9.1.1 | MIT | https://github.com/ionic-team/capacitor |
| @capacitor/core | 9.1.1 | MIT | https://github.com/ionic-team/capacitor |
| @capacitor/geolocation | 9.0.0 | MIT | https://github.com/ionic-team/capacitor-geolocation |
| @capacitor/ios | 9.1.1 | MIT | https://github.com/ionic-team/capacitor |
| @capacitor/synapse | 1.0.4 | ISC | https://www.npmjs.com/package/@capacitor/synapse |
| @react-leaflet/core | 3.0.0 | Hippocratic-2.1 | https://github.com/PaulLeCam/react-leaflet |
| @reduxjs/toolkit | 2.16.0 | MIT | https://github.com/reduxjs/redux-toolkit |
| @standard-schema/spec | 1.1.0 | MIT | https://github.com/standard-schema/standard-schema |
| @standard-schema/utils | 0.3.0 | MIT | https://github.com/standard-schema/standard-schema |
| @tanstack/query-core | 5.108.7 | MIT | https://github.com/TanStack/query |
| @tanstack/react-query | 5.108.7 | MIT | https://github.com/TanStack/query |
| @types/d3-array | 3.2.2 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-color | 3.1.3 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-ease | 3.0.2 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-interpolate | 3.0.4 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-path | 3.1.1 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-scale | 4.0.9 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-shape | 3.2.0 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-time | 3.0.4 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/d3-timer | 3.0.2 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/node | 26.6.12 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/qrcode | 1.5.6 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/react | 19.3.3 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| @types/use-sync-external-store | 0.0.6 | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped |
| ansi-regex | 5.0.1 | MIT | https://github.com/chalk/ansi-regex |
| ansi-styles | 4.3.0 | MIT | https://github.com/chalk/ansi-styles |
| camelcase | 5.3.1 | MIT | https://github.com/sindresorhus/camelcase |
| cliui | 6.0.0 | ISC | http://github.com/yargs/cliui |
| clsx | 2.1.1 | MIT | https://github.com/lukeed/clsx |
| color-convert | 2.0.1 | MIT | https://github.com/Qix-/color-convert |
| color-name | 1.1.4 | MIT | https://github.com/git@github.com:colorjs/color-name |
| cookie | 1.1.1 | MIT | https://github.com/jshttp/cookie |
| csstype | 3.2.4 | MIT | https://github.com/frenic/csstype |
| d3-array | 3.2.5 | ISC | https://github.com/d3/d3-array |
| d3-color | 3.1.1 | ISC | https://github.com/d3/d3-color |
| d3-ease | 3.0.2 | BSD-3-Clause | https://github.com/d3/d3-ease |
| d3-format | 3.1.3 | ISC | https://github.com/d3/d3-format |
| d3-interpolate | 3.0.2 | ISC | https://github.com/d3/d3-interpolate |
| d3-path | 3.1.1 | ISC | https://github.com/d3/d3-path |
| d3-scale | 4.0.3 | ISC | https://github.com/d3/d3-scale |
| d3-shape | 3.2.1 | ISC | https://github.com/d3/d3-shape |
| d3-time | 3.1.1 | ISC | https://github.com/d3/d3-time |
| d3-time-format | 4.1.1 | ISC | https://github.com/d3/d3-time-format |
| d3-timer | 3.0.2 | ISC | https://github.com/d3/d3-timer |
| decamelize | 1.2.0 | MIT | https://github.com/sindresorhus/decamelize |
| decimal.js-light | 2.5.1 | MIT | https://github.com/MikeMcl/decimal.js-light |
| dijkstrajs | 1.0.3 | MIT | https://github.com/tcort/dijkstrajs |
| emoji-regex | 8.0.0 | MIT | https://github.com/mathiasbynens/emoji-regex |
| es-toolkit | 1.54.0 | MIT | https://github.com/toss/es-toolkit |
| eventemitter3 | 5.0.4 | MIT | https://github.com/primus/eventemitter3 |
| find-up | 4.1.0 | MIT | https://github.com/sindresorhus/find-up |
| get-caller-file | 2.0.5 | ISC | https://github.com/stefanpenner/get-caller-file |
| immer | 11.2.14 | MIT | https://github.com/immerjs/immer |
| internmap | 2.0.3 | ISC | https://github.com/mbostock/internmap |
| is-fullwidth-code-point | 3.0.0 | MIT | https://github.com/sindresorhus/is-fullwidth-code-point |
| leaflet | 1.9.4 | BSD-2-Clause | https://github.com/Leaflet/Leaflet |
| locate-path | 5.0.0 | MIT | https://github.com/sindresorhus/locate-path |
| lucide-react | 1.91.0 | ISC | https://github.com/lucide-icons/lucide |
| p-limit | 2.3.0 | MIT | https://github.com/sindresorhus/p-limit |
| p-locate | 4.1.0 | MIT | https://github.com/sindresorhus/p-locate |
| p-try | 2.2.0 | MIT | https://github.com/sindresorhus/p-try |
| path-exists | 4.0.0 | MIT | https://github.com/sindresorhus/path-exists |
| pngjs | 5.0.0 | MIT | https://github.com/lukeapage/pngjs |
| qrcode | 1.5.4 | MIT | https://github.com/soldair/node-qrcode |
| react | 19.3.1 | MIT | https://github.com/react/react |
| react-dom | 19.3.1 | MIT | https://github.com/react/react |
| react-is | 19.3.1 | MIT | https://github.com/react/react |
| react-leaflet | 5.0.0 | Hippocratic-2.1 | https://github.com/PaulLeCam/react-leaflet |
| react-redux | 9.3.1 | MIT | https://github.com/reduxjs/react-redux |
| react-router | 7.18.7 | MIT | https://github.com/remix-run/react-router |
| react-router-dom | 7.18.7 | MIT | https://github.com/remix-run/react-router |
| recharts | 3.11.3 | MIT | https://github.com/recharts/recharts |
| redux | 5.0.1 | MIT | https://github.com/reduxjs/redux |
| redux-thunk | 3.1.0 | MIT | https://github.com/reduxjs/redux-thunk |
| require-directory | 2.1.1 | MIT | https://github.com/troygoode/node-require-directory |
| require-main-filename | 2.0.0 | ISC | https://github.com/yargs/require-main-filename |
| reselect | 5.2.0 | MIT | https://github.com/reduxjs/reselect |
| scheduler | 0.28.0 | MIT | https://github.com/react/react |
| set-blocking | 2.0.0 | ISC | https://github.com/yargs/set-blocking |
| set-cookie-parser | 2.7.3 | MIT | https://github.com/nfriedly/set-cookie-parser |
| string-width | 4.2.3 | MIT | https://github.com/sindresorhus/string-width |
| strip-ansi | 6.0.1 | MIT | https://github.com/chalk/strip-ansi |
| tailwind-merge | 3.7.3 | MIT | https://github.com/dcastil/tailwind-merge |
| tiny-invariant | 1.3.3 | MIT | https://github.com/alexreardon/tiny-invariant |
| tslib | 2.9.1 | 0BSD | https://github.com/Microsoft/tslib |
| undici-types | 8.9.0 | MIT | https://github.com/nodejs/undici |
| use-sync-external-store | 1.7.0 | MIT | https://github.com/react/react |
| victory-vendor | 38.2.0 | MIT AND ISC AND BSD-3-Clause | https://github.com/FormidableLabs/victory |
| which-module | 2.0.1 | ISC | https://github.com/nexdrew/which-module |
| wrap-ansi | 6.2.0 | MIT | https://github.com/chalk/wrap-ansi |
| y18n | 4.0.3 | ISC | https://github.com/git@github.com:yargs/y18n |
| yargs | 15.4.1 | MIT | https://github.com/yargs/yargs |
| yargs-parser | 18.1.3 | ISC | https://github.com/yargs/yargs-parser |

</details>

## 3. Runtime dan infrastruktur

| Nama | Versi | Lisensi | Sumber |
|---|---|---|---|
| Python | 3.12 (image `python:3.12-slim`) | PSF-2.0 | https://www.python.org |
| SQLite (modul bawaan Python) | bawaan Python 3.12 | Public domain | https://sqlite.org |
| Caddy (server web dan HTTPS) | 2 (image `caddy:2-alpine`) | Apache-2.0 | https://github.com/caddyserver/caddy |
| Node.js (hanya saat build frontend) | 20 (image `node:20-alpine`) | MIT | https://nodejs.org |
| Docker Compose | sesuai server | Apache-2.0 | https://github.com/docker/compose |

## 4. Layanan dan aset pihak ketiga saat aplikasi berjalan

| Nama | Dipakai untuk | Lisensi / ketentuan | Alternatif open source |
|---|---|---|---|
| API MAGMA Indonesia, PVMBG | Status, laporan, rekomendasi, kajian, peta zona (WMS), cek titik | Data resmi PVMBG, akses sesuai ketentuan lomba | Komponen utama, tidak diganti |
| Ubin peta OpenStreetMap (`tile.openstreetmap.org`) | Peta dasar di semua peta | Data ODbL, © OpenStreetMap contributors | Sudah open source; bisa diganti server ubin sendiri |
| Ubin peta CARTO Light (`basemaps.cartocdn.com`) | Pilihan peta dasar kedua di halaman Peta | Layanan CARTO, data © OpenStreetMap | Pilihan "OSM" di peta yang sama |
| Google Fonts | Huruf Plus Jakarta Sans dan Source Serif 4 | Hurufnya SIL Open Font License 1.1; layanannya milik Google | Berkas huruf yang sama bisa disimpan sendiri di `frontend/public` |
| Data OpenStreetMap (fasilitas, titik kumpul) | Daftar fasilitas di Lembar Desa | ODbL | Sudah open data |
| Kode wilayah Kemendagri (Kepmendagri No. 300.2.2-2138 Tahun 2025) | Pencarian desa | Data pemerintah | — |
| Foto Wikimedia Commons | Foto ilustrasi gunung | CC0, CC BY, CC BY-SA, domain publik; kredit per foto di [DATA.md](DATA.md) | — |

## 5. Aplikasi Android dan iOS (opsional)

Kode aplikasi seluler dibangun dengan Capacitor (`@capacitor/android`, `@capacitor/ios`, `@capacitor/geolocation`, MIT) di atas Android Platform API dan iOS SDK, yang diizinkan oleh Ketentuan Teknis §10 butir 4.

## Cara memperbarui daftar ini

```
# Python: buat venv bersih, pasang requirements, lalu baca metadata paket
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt -r backend/requirements.txt
# Frontend
cd frontend && npm ci && npm ls --all --omit=dev
```
