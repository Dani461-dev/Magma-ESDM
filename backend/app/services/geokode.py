"""Mencari titik perkiraan untuk desa yang belum punya titik acuan, lewat OpenStreetMap Nominatim.

Yang dikirim ke layanan luar hanya NAMA WILAYAH yang dipilih warga dari menu (desa, kecamatan, kabupaten, provinsi),
bukan lokasi atau identitas warga. Hasil disimpan di tabel wilayah_titik supaya satu desa hanya dicari sekali.
Kebijakan Nominatim: maksimal 1 permintaan per detik, dengan nama klien yang jelas. Hasil BUKAN titik resmi:
ia selalu diberi tahu ke warga lengkap dengan tingkat ketelitiannya (desa, kecamatan, atau kabupaten).
"""
from __future__ import annotations

import re
import threading
import time
from typing import Any

import httpx

from .. import db

URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "LensaMAGMA/1.0 (aplikasi hackathon; pencarian nama wilayah)"
JEDA_DETIK = 1.1
_kunci = threading.Lock()
_terakhir = 0.0

BATAS_INDONESIA = (-11.5, 6.5, 94.0, 141.5)  # lat min, lat max, lon min, lon max


def _bersih(nama: str | None) -> str:
    return re.sub(r"^(kabupaten|kab\.?)\s+", "", (nama or "").strip(), flags=re.I)


def _cari(q: str, wajib: list[str]) -> tuple[float, float] | None:
    """Satu permintaan; hasil dipakai hanya kalau nama kabupaten/provinsi yang dicari muncul di alamat hasilnya."""
    global _terakhir
    with _kunci:
        tunggu = JEDA_DETIK - (time.time() - _terakhir)
        if tunggu > 0:
            time.sleep(tunggu)
        try:
            r = httpx.get(
                URL,
                params={"q": q, "format": "jsonv2", "limit": 5, "countrycodes": "id", "accept-language": "id"},
                headers={"User-Agent": USER_AGENT},
                timeout=8.0,
            )
            data: list[dict[str, Any]] = r.json() if r.status_code == 200 else []
        except (httpx.HTTPError, ValueError):
            data = []
        finally:
            _terakhir = time.time()
    for item in data:
        alamat = str(item.get("display_name") or "").lower()
        try:
            lat, lon = float(item["lat"]), float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (BATAS_INDONESIA[0] <= lat <= BATAS_INDONESIA[1] and BATAS_INDONESIA[2] <= lon <= BATAS_INDONESIA[3]):
            continue
        if all(w.lower() in alamat for w in wajib if w):
            return lat, lon
    return None


def titik_desa(desa: dict[str, Any]) -> dict[str, Any] | None:
    """-> {lat, lon, tingkat: desa|kecamatan|kabupaten, resmi: bool} atau None kalau tidak ketemu."""
    if desa.get("lat") is not None and desa.get("lon") is not None:
        return {"lat": desa["lat"], "lon": desa["lon"], "tingkat": "desa", "resmi": True}
    cache = db.ambil_titik_wilayah(desa["kode"])
    if cache:
        return {**cache, "resmi": False}
    kab, prov = _bersih(desa.get("kabupaten")), desa.get("provinsi") or ""
    kec, nama = desa.get("kecamatan") or "", desa.get("nama") or ""
    percobaan = [
        ("desa", f"{nama}, {kec}, {desa.get('kabupaten')}, {prov}", [kab]),
        ("kecamatan", f"{kec}, {desa.get('kabupaten')}, {prov}", [kab]),
        ("kabupaten", f"{desa.get('kabupaten')}, {prov}", [prov]),
    ]
    for tingkat, q, wajib in percobaan:
        if tingkat != "kabupaten" and not (nama if tingkat == "desa" else kec):
            continue
        hasil = _cari(q, wajib)
        if hasil:
            db.simpan_titik_wilayah(desa["kode"], hasil[0], hasil[1], tingkat)
            return {"lat": hasil[0], "lon": hasil[1], "tingkat": tingkat, "resmi": False}
    return None
