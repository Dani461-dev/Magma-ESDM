"""Tarik fasilitas penting dari OpenStreetMap (Overpass) SEKALI per wilayah, simpan mentah di data/osm/.

Data OpenStreetMap berlisensi ODbL (c) kontributor OpenStreetMap; simpan terpisah dari data PVMBG dan
tampilkan atribusi. Tidak ada data pengguna dalam permintaan (hanya nama kabupaten).
    python -m lensa.osm_tarik "Kabupaten Garut" garut
Berkas yang sudah ada tidak ditarik ulang (hapus berkasnya bila ingin menarik lagi).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

OSM_DIR = Path(__file__).resolve().parent.parent / "data" / "osm"
OVERPASS = ["https://overpass.openstreetmap.fr/api/interpreter",
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]   # cadangan; satu percobaan per server
UA = "lensa-magma-hackathon/1.0 (data fasilitas sekali tarik)"


# Di OSM, `name` relasi kabupaten sering tanpa kata "Kabupaten" (Garut = "Garut"; "Kabupaten Garut" ada di
# official_name), sehingga pencarian berdasarkan nama menghasilkan 0 elemen. Id relasi dipakai bila diketahui.
RELASI_KABUPATEN = {"Kabupaten Garut": 14925429, "Kabupaten Sidoarjo": 9677345, "Kabupaten Lumajang": 9674157}


def query(nama_kab: str) -> str:
    if nama_kab in RELASI_KABUPATEN:
        pilih = f"rel({RELASI_KABUPATEN[nama_kab]});"
    else:
        pilih = f'rel["boundary"="administrative"]["name"="{nama_kab}"];'
    return f"""[out:json][timeout:120];
{pilih}
map_to_area->.a;
(
  nwr["amenity"~"^(hospital|clinic|doctors|townhall)$"](area.a);
  nwr["healthcare"~"^(hospital|clinic|centre|doctor)$"](area.a);
  nwr["emergency"="assembly_point"](area.a);
);
out center tags;"""


def query_bbox(s: float, w: float, n: float, e: float) -> str:
    return f"""[out:json][timeout:120][bbox:{s},{w},{n},{e}];
(
  nwr["amenity"~"^(hospital|clinic|doctors|townhall)$"];
  nwr["healthcare"~"^(hospital|clinic|centre|doctor)$"];
);
out center tags;"""


def tarik(nama_kab: str, kunci: str, bbox: tuple[float, float, float, float] | None = None) -> Path:
    OSM_DIR.mkdir(parents=True, exist_ok=True)
    tujuan = OSM_DIR / f"raw_{kunci}.json"
    if tujuan.exists():
        print("sudah ada, tidak ditarik ulang:", tujuan)
        return tujuan
    body, galat = None, []
    for url in OVERPASS:
        try:
            r = httpx.post(url, data={"data": query_bbox(*bbox) if bbox else query(nama_kab)}, headers={"User-Agent": UA}, timeout=180)
            r.raise_for_status()
            body = r.json()
            break
        except Exception as e:  # satu percobaan per server; tidak diulang-ulang
            galat.append(f"{url}: {type(e).__name__} {e}")
    if body is None:
        raise SystemExit("Overpass gagal:\n" + "\n".join(galat))
    if not body.get("elements"):
        raise SystemExit("Overpass mengembalikan 0 elemen (nama wilayah tidak cocok atau server sibuk); "
                         "tidak disimpan supaya bisa dicoba ulang.")
    body["_lensa"] = {"wilayah": nama_kab, "sumber": "OpenStreetMap via Overpass API",
                      "lisensi": "ODbL, (c) kontributor OpenStreetMap",
                      "osm3s": body.get("osm3s", {})}
    tujuan.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    print("tersimpan:", tujuan, "elemen:", len(body.get("elements", [])))
    return tujuan


if __name__ == "__main__":
    # python -m lensa.osm_tarik "Kabupaten Garut" garut [selatan barat utara timur]
    kotak = tuple(float(x) for x in sys.argv[3:7]) if len(sys.argv) >= 7 else None
    tarik(sys.argv[1], sys.argv[2], kotak)
