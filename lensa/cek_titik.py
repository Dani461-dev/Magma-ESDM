"""Cek satu titik koordinat terhadap peta resmi PVMBG (WMS GetFeatureInfo).

- Lapisan: Zona Kerentanan Gerakan Tanah, KRB Gunung Api, Zona Rekomendasi Gunung Api.
- Atribut zona ditampilkan APA ADANYA dari PVMBG; Lensa tidak menilai, tidak memberi skor,
  dan tidak menyebut titik "aman"/"rawan".
- Gagal-tertutup: kalau lapisan tidak dapat diperiksa, hasilnya 'tidak_dapat_diperiksa',
  BUKAN 'tidak ada zona'.
- Cache 24 jam per titik (koordinat dibulatkan 4 desimal, ~11 m) supaya tidak menarik WMS
  berulang (aturan panitia: wajib cache, jangan tarik massal).

Pemakaian: python -m lensa.cek_titik -7.4700 107.7000
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone

from lensa.gateway import Gateway

WMS_PATH = "/api/public/geohazard/map-layer/wms"
LAPISAN = {
    "pmbgi:zkgt_indonesia": "Zona Kerentanan Gerakan Tanah",
    "pmbgi:KRB_GA_2023_KSP": "Kawasan Rawan Bencana Gunung Api",
    "pmbgi:ga_rek": "Peta Zona Rekomendasi Gunung Api",
}
CACHE_S = 24 * 3600
HALF = 0.005           # bbox ±0.005° (~1,1 km), 101x101 piksel -> ~11 m per piksel
BATAS_INDONESIA = (-11.5, 6.5, 94.0, 141.5)   # lat_min, lat_max, lon_min, lon_max
# Kolom yang ditampilkan per lapisan (nilai tetap apa adanya; hanya label kolom dari Lensa).
# Kode yang artinya tidak terdokumentasi (mis. indga, RADUM, TYPZON) tidak ditafsirkan.
TAMPIL = {
    "pmbgi:zkgt_indonesia": [("unsur", "Kelas zona"), ("keterangan", "Keterangan"),
                             ("tahun", "Tahun peta"), ("wilayah", "Wilayah peta")],
    "pmbgi:KRB_GA_2023_KSP": [("namobj", "Gunung api"), ("remark", "Keterangan"),
                              ("thterbit", "Tahun terbit")],
    "pmbgi:ga_rek": [("NAMOBJ", "Gunung api"), ("REKOM", "Rekomendasi pada peta"),
                     ("THNREK", "Tahun rekomendasi")],
}
# Tidak pernah ditampilkan: path = lokasi file internal server; stsapi = angka level status
# (status hanya boleh tampil dari status_resmi()).
TERSEMBUNYI = {"path", "stsapi"}
ATRIBUT_TEKNIS = ("objectid", "shape_", "fid", "gid")
CATATAN_TERPOTONG = "teks dari peta terpotong di sumber; rujukan lengkap ada di laporan MAGMA"
CATATAN = ("Ketiadaan zona pada peta tidak berarti tidak ada bahaya. "
           "Sumber: MAGMA Indonesia, PVMBG. Aplikasi ini bukan kanal peringatan resmi PVMBG.")


class InputTidakValid(ValueError):
    pass


def validasi(lat, lon) -> tuple[float, float]:
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        raise InputTidakValid("Koordinat harus berupa angka")
    lat_min, lat_max, lon_min, lon_max = BATAS_INDONESIA
    if not (lat_min <= lat <= lat_max and lon_min <= lon <= lon_max):
        raise InputTidakValid("Koordinat di luar wilayah Indonesia")
    return round(lat, 4), round(lon, 4)


def params_featureinfo(layer: str, lat: float, lon: float) -> dict:
    return {
        "service": "WMS", "version": "1.1.1", "request": "GetFeatureInfo",
        "layers": layer, "query_layers": layer, "styles": "", "srs": "EPSG:4326",
        "bbox": f"{lon - HALF:.4f},{lat - HALF:.4f},{lon + HALF:.4f},{lat + HALF:.4f}",
        "width": 101, "height": 101, "x": 50, "y": 50, "info_format": "application/json",
    }


def _terpotong(v) -> bool:
    return isinstance(v, str) and (v.rstrip().endswith("*") or len(v) >= 250)


def ringkas_fitur(layer: str, body) -> tuple[str, list[dict]]:
    """Kembalikan (status, daftar zona). status: ada_zona | tidak_ada_zona | tidak_dapat_diperiksa.
    Tiap zona: {'tampil': [{label, nilai, terpotong}], 'atribut_lengkap': {...}}."""
    if not isinstance(body, dict) or body.get("type") != "FeatureCollection":
        return "tidak_dapat_diperiksa", []
    zona = []
    for f in body.get("features") or []:
        props = f.get("properties") or {}
        lengkap = {k: v for k, v in props.items()
                   if v not in (None, "") and k.lower() not in TERSEMBUNYI
                   and not k.lower().startswith(ATRIBUT_TEKNIS)}
        tampil = [{"label": label, "nilai": props[k], "terpotong": _terpotong(props[k])}
                  for k, label in TAMPIL.get(layer, []) if props.get(k) not in (None, "")]
        zona.append({"tampil": tampil, "atribut_lengkap": lengkap})
    return ("ada_zona" if zona else "tidak_ada_zona"), zona


def cek_titik(gw: Gateway, lat, lon) -> dict:
    lat, lon = validasi(lat, lon)
    hasil = []
    for layer, nama in LAPISAN.items():
        try:
            status_http, body = gw.get(WMS_PATH, params_featureinfo(layer, lat, lon),
                                       auth=False, max_age_s=CACHE_S)
            status, zona = (ringkas_fitur(layer, body) if status_http == 200
                            else ("tidak_dapat_diperiksa", []))
        except Exception as e:  # jaringan, kuota, dll. -> gagal-tertutup
            status, zona = "tidak_dapat_diperiksa", []
            status_http = type(e).__name__
        hasil.append({"lapisan": layer, "nama_lapisan": nama, "status": status,
                      "zona": zona, "http": status_http})
    return {"lat": lat, "lon": lon, "diperiksa_at": datetime.now(timezone.utc).isoformat(),
            "hasil": hasil, "catatan": CATATAN}


def teks(h: dict) -> str:
    out = [f"Titik {h['lat']}, {h['lon']}"]
    for r in h["hasil"]:
        if r["status"] == "ada_zona":
            for z in r["zona"]:
                out.append(f"- {r['nama_lapisan']}:")
                for t in z["tampil"]:
                    out.append(f"    {t['label']}: {t['nilai']}"
                               + (f" ({CATATAN_TERPOTONG})" if t["terpotong"] else ""))
        elif r["status"] == "tidak_ada_zona":
            out.append(f"- {r['nama_lapisan']}: titik ini tidak berada di dalam zona pada lapisan ini")
        else:
            out.append(f"- {r['nama_lapisan']}: belum dapat diperiksa — lihat MAGMA")
    out.append(h["catatan"])
    return "\n".join(out)


if __name__ == "__main__":
    print(teks(cek_titik(Gateway(), sys.argv[1], sys.argv[2])))
