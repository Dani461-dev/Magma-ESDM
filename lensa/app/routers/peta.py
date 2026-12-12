from __future__ import annotations

from fastapi import APIRouter, Request, Response

from lensa.magma_client import MagmaClient, MagmaConfig

from ..config import get_settings
from ..errors import error_response

router = APIRouter(prefix="/api/peta", tags=["peta"])

# Proxy WMS agar browser tidak memanggil ESDM langsung.
# Hanya meneruskan ke endpoint WMS publik yang diizinkan.


@router.get("/wms")
def proxy_wms(request: Request):
    params = dict(request.query_params)
    # paksa endpoint yang diizinkan
    service = params.get("service", "").upper()
    req = params.get("request", "").upper()
    allowed = {"GETMAP", "GETFEATUREINFO", "GETLEGENDGRAPHIC"}
    if req and req not in allowed:
        return error_response(400, "parameter_tidak_valid", "Request WMS tidak diizinkan.")
    if service and service != "WMS":
        return error_response(400, "parameter_tidak_valid", "Service WMS tidak valid.")

    client = MagmaClient(MagmaConfig.from_env(db_path=get_settings().db_path))
    try:
        # Panggil endpoint publik; cache ditangani MagmaClient untuk JSON.
        # Untuk image/png, kita ambil langsung via httpx client.
        # Gunakan cache file sederhana? Untuk sekarang forward langsung dengan batasan.
        headers = {}
        r = client.client.get("/api/public/geohazard/map-layer/wms", params=params, headers=headers)
        content_type = r.headers.get("content-type", "application/octet-stream")
        # jangan cache body biner di DB JSON; cukup forward.
        return Response(content=r.content, status_code=r.status_code, media_type=content_type)
    except Exception:
        return error_response(503, "data_belum_tersedia", "Proxy peta tidak dapat diakses.")
    finally:
        client.close()
