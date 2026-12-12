from __future__ import annotations

from typing import Any

from ..gateway import gateway
from ..status import status_payload
from .kajian import haversine_km


async def nearest_volcano_recommendation(lat: float, lon: float) -> dict[str, Any] | None:
    payload = await status_payload()
    best: tuple[float, dict[str, Any]] | None = None
    for volcano in payload.get("gunung", []):
        volcano_lat, volcano_lon = volcano.get("lat"), volcano.get("lon")
        if volcano_lat is None or volcano_lon is None:
            continue
        distance = haversine_km(lat, lon, float(volcano_lat), float(volcano_lon))
        if best is None or distance < best[0]:
            best = (distance, volcano)
    if best is None:
        return None

    distance, volcano = best
    code = volcano.get("kode")
    report: dict[str, Any] = {}
    url = None
    try:
        listing = await gateway.fetch_json("/api/v2/volcano/var", ttl=300)
        items = listing["data"] if isinstance(listing["data"], list) else []
        item = next(
            (it for it in items if (it.get("gunung_api") or {}).get("code") == code), None
        )
        if item:
            report = item.get("laporan_terakhir") or {}
            url = item.get("url")
    except Exception:  # noqa: BLE001 - recommendation is best-effort context
        report = {}

    return {
        "kode": code,
        "nama": volcano.get("nama"),
        "jarak_km": distance,
        "status_teks": volcano.get("statusText"),
        "status_tanggal": volcano.get("statusDate"),
        "rekomendasi": report.get("rekomendasi"),
        "noticenumber": report.get("noticenumber"),
        "tanggal": report.get("tanggal"),
        "url": url,
    }
