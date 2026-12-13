from __future__ import annotations

import hashlib
import time

import httpx
from fastapi import APIRouter, HTTPException, Request, Response

from .. import config
from ..gateway import gateway
from ..normalize import iso

router = APIRouter(prefix="/api/peta", tags=["peta"])


@router.get("/wms")
async def wms(request: Request) -> Response:
    """Alias of the WMS proxy under the v3.5 /api/peta path."""
    params = dict(request.query_params)
    result = await gateway.fetch_wms(params)
    headers = {
        "Cache-Control": "public, max-age=3600",
        "X-Data-Source": config.SOURCE,
        "X-Data-Fetched-At": iso(result["fetched_at"]) or "",
        "X-Data-Stale": "true" if result["is_stale"] else "false",
        "X-Disclaimer": config.DISCLAIMER,
    }
    if result.get("error"):
        headers["X-Data-Error"] = str(result["error"])[:120]
    return Response(
        content=result["content"],
        media_type=result.get("content_type") or "application/octet-stream",
        headers=headers,
    )


_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
_TILE_UA = "LensaMAGMA/1.0 (aplikasi hackathon MAGMA API; +https://github.com/Dani461-dev/Magma-ESDM)"
_TILE_TTL = 7 * 86400
_tile_client: httpx.AsyncClient | None = None


@router.get("/tile/{z}/{x}/{y}.png")
async def tile(z: int, x: int, y: int) -> Response:
    """Proxy tile OpenStreetMap: User-Agent aplikasi yang jelas dan cache disk sesuai kebijakan tile OSM.

    Peramban tidak meminta langsung ke server OSM, yang memblokir (403) permintaan tanpa
    identitas aplikasi yang memadai.
    """
    if not (0 <= z <= 19) or not (0 <= x < 2**z) or not (0 <= y < 2**z):
        raise HTTPException(status_code=404, detail="Tile di luar jangkauan")
    path = config.WMS_CACHE_DIR / f"osm-{hashlib.sha1(f'{z}/{x}/{y}'.encode()).hexdigest()}.png"
    headers = {"Cache-Control": "public, max-age=86400"}
    if path.exists() and time.time() - path.stat().st_mtime <= _TILE_TTL:
        return Response(content=path.read_bytes(), media_type="image/png", headers=headers)
    global _tile_client
    if _tile_client is None:
        _tile_client = httpx.AsyncClient(timeout=10, headers={"User-Agent": _TILE_UA})
    try:
        response = await _tile_client.get(_TILE_URL.format(z=z, x=x, y=y))
    except httpx.HTTPError:
        if path.exists():
            return Response(content=path.read_bytes(), media_type="image/png", headers=headers)
        raise HTTPException(status_code=502, detail="Server tile tidak terjangkau")
    if response.status_code != 200 or not response.headers.get("content-type", "").startswith("image/"):
        if path.exists():
            return Response(content=path.read_bytes(), media_type="image/png", headers=headers)
        raise HTTPException(status_code=502, detail=f"Server tile menjawab {response.status_code}")
    path.write_bytes(response.content)
    return Response(content=response.content, media_type="image/png", headers=headers)
