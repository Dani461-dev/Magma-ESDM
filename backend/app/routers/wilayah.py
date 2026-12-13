"""Menu bertingkat provinsi -> kabupaten -> kecamatan -> desa, dan titik untuk desa yang dipilih."""
from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from .. import db
from ..normalize import envelope
from ..services import geokode
from .admin import ip_klien

router = APIRouter(prefix="/api/wilayah", tags=["wilayah"])

_riwayat: dict[str, deque[float]] = defaultdict(deque)
BATAS_TITIK_PER_MENIT = 12


def _boleh(ip: str) -> bool:
    t = time.time()
    q = _riwayat[ip]
    while q and t - q[0] > 60:
        q.popleft()
    if len(q) >= BATAS_TITIK_PER_MENIT:
        return False
    q.append(t)
    return True


@router.get("")
async def pilihan(
    tingkat: str = Query(..., pattern="^(provinsi|kabupaten|kecamatan|desa)$"),
    provinsi: str | None = Query(None, max_length=80),
    kabupaten: str | None = Query(None, max_length=80),
    kecamatan: str | None = Query(None, max_length=80),
) -> dict[str, Any]:
    if tingkat in ("kabupaten", "kecamatan", "desa") and not provinsi:
        raise HTTPException(422, "Pilih provinsi dulu.")
    if tingkat in ("kecamatan", "desa") and not kabupaten:
        raise HTTPException(422, "Pilih kabupaten/kota dulu.")
    if tingkat == "desa" and not kecamatan:
        raise HTTPException(422, "Pilih kecamatan dulu.")
    rows = db.daftar_wilayah(tingkat, provinsi, kabupaten, kecamatan)
    return envelope({"tingkat": tingkat, "pilihan": rows}, source_label="Kode wilayah Kemendagri (dataset lokal)")


@router.get("/titik")
async def titik(request: Request, kode: str = Query(..., pattern=r"^[0-9.]{4,20}$")) -> dict[str, Any]:
    desa = db.get_desa(kode)
    if not desa:
        raise HTTPException(404, "Kode desa tidak dikenal.")
    if desa.get("lat") is None and not _boleh(ip_klien(request)):
        raise HTTPException(429, "Terlalu banyak pencarian titik. Coba lagi sebentar lagi.")
    hasil = await asyncio.to_thread(geokode.titik_desa, desa)
    if not hasil:
        return envelope({"ditemukan": False, "desa": desa["nama"], "pesan": "Titik wilayah ini belum bisa dicari. Klik langsung di peta untuk memilih titiknya."})
    if hasil["resmi"]:
        label = "Titik acuan desa dari data Lensa."
    else:
        label = {
            "desa": "Titik perkiraan desa dari OpenStreetMap, bukan titik resmi. Klik peta kalau rumah Anda di tempat lain.",
            "kecamatan": "Titik desa tidak ditemukan, jadi dipakai titik perkiraan kecamatan dari OpenStreetMap. Klik peta untuk titik yang lebih tepat.",
            "kabupaten": "Titik desa dan kecamatan tidak ditemukan, jadi dipakai titik perkiraan kabupaten dari OpenStreetMap. Klik peta untuk titik yang lebih tepat.",
        }[hasil["tingkat"]]
    return envelope({"ditemukan": True, "desa": desa["nama"], "kecamatan": desa.get("kecamatan"), "kabupaten": desa.get("kabupaten"), "lat": hasil["lat"], "lon": hasil["lon"], "tingkat": hasil["tingkat"], "resmi": hasil["resmi"], "catatan": label}, source_label="Data wilayah Lensa dan OpenStreetMap")
