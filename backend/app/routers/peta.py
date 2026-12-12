from __future__ import annotations

from fastapi import APIRouter, Request, Response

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
