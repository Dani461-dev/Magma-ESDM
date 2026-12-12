from __future__ import annotations

from fastapi import APIRouter, Body

from ..db import connect
from ..errors import error_response
from .api import zona_resmi

router = APIRouter(prefix="/api", tags=["lembar-desa"])


@router.post("/lembar-desa/titik")
def lembar_desa_titik(payload: dict = Body(...)):
    # Koordinat dipakai hanya untuk perhitungan respons; jangan simpan ke DB/log.
    lat = payload.get("lat")
    lon = payload.get("lon")
    nama = payload.get("nama") or "Titik dipilih"
    if lat is None or lon is None:
        return error_response(400, "parameter_tidak_valid", "lat dan lon wajib diisi.")

    # zona resmi (akan memanggil proxy WMS via gateway cache)
    zona = zona_resmi({"lat": lat, "lon": lon})
    if isinstance(zona, dict) and zona.get("error"):
        return zona

    # kajian sekitar (pakai tabel kajian bila ada)
    con = connect()
    try:
        has = con.execute("SELECT name FROM sqlite_master WHERE name='kajian'").fetchone()
        kajian = {"items": [], "jumlah": 0}
        if has:
            from gerakantanah.lokasi import kajian_sekitar as _kajian
            kajian = _kajian(lat, lon, radius_km=float(payload.get("radius_km") or 10), con=con, batas=10)
    finally:
        con.close()

    return {
        "nama_lokasi": nama,
        "lat": zona.get("lat"),
        "lon": zona.get("lon"),
        "zona_resmi": zona,
        "kajian_sekitar": kajian,
        "sumber": "MAGMA Indonesia, PVMBG",
        "diambil": zona.get("diambil"),
        "kedaluwarsa": False,
        "turunan": True,
        "disclaimer": "Lembar ini bukan peringatan resmi PVMBG. Cek MAGMA untuk informasi terkini.",
        "catatan_privasi": "Koordinat dipakai sekali untuk membuat lembar ini dan tidak disimpan.",
    }
