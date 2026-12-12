from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .. import config, db
from ..normalize import envelope
from ..services.kajian import (
    category_summary,
    kajian_sekitar,
    similar_kajian,
)

router = APIRouter(prefix="/api", tags=["kajian"])


class KajianSekitarIn(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(config.KAJIAN_RADIUS_DEFAULT_KM, gt=0, le=50)


@router.post("/kajian-sekitar")
async def kajian_sekitar_post(body: KajianSekitarIn) -> dict[str, Any]:
    """Dipakai frontend: koordinat di body, bukan di URL/log akses."""
    return _kajian_sekitar(body.lat, body.lon, body.radius_km)


@router.get("/kajian-sekitar")
async def kajian_sekitar_endpoint(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(config.KAJIAN_RADIUS_DEFAULT_KM, gt=0, le=50),
) -> dict[str, Any]:
    return _kajian_sekitar(lat, lon, radius_km)


def _kajian_sekitar(lat: float, lon: float, radius_km: float) -> dict[str, Any]:
    rows = kajian_sekitar(lat, lon, radius_km)
    total = db.count_kajian()
    data: dict[str, Any] = {
        "titik": {"lat": lat, "lon": lon},
        "radius_km": radius_km,
        "jumlah_kajian_tersimpan": total,
        "kajian": rows,
        "ringkasan_kategori": category_summary(rows),
        "catatan_turunan": "Jarak dan kategori adalah informasi turunan Lensa.",
    }
    if not rows:
        data["pesan"] = (
            "Belum ada kajian PVMBG di sekitar titik ini. Kajian dibuat atas permintaan "
            "daerah, jadi ketiadaan kajian tidak berarti tidak ada bahaya."
        )
    if total == 0:
        data["pesan_impor"] = (
            "Tabel kajian masih kosong. Jalankan scripts/sync_kajian.py untuk menarik "
            "kajian gerakan tanah dari MAGMA."
        )
    return envelope(data, derived=True, extra_meta={"label_turunan": config.DERIVED_LABEL})


@router.get("/kasus-mirip/{kajian_id}")
async def kasus_mirip(kajian_id: str) -> dict[str, Any]:
    target = db.get_kajian(kajian_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Kajian tidak ditemukan")
    cases = similar_kajian(kajian_id, top_n=3)
    data = {
        "kajian_id": kajian_id,
        "judul": target.get("judul"),
        "kasus_mirip": cases,
        "metode": "Kemiripan kata (cosine) sebagai pengganti sementara embedding; label turunan.",
        "catatan": "Kasus mirip adalah informasi turunan Lensa, bukan klasifikasi resmi PVMBG.",
    }
    return envelope(data, derived=True, extra_meta={"label_turunan": config.DERIVED_LABEL})


@router.get("/kajian")
async def list_kajian_endpoint(
    limit: int = Query(50, ge=1, le=500),
) -> dict[str, Any]:
    rows = db.list_kajian()
    return envelope(
        {"total": len(rows), "kajian": rows[:limit]},
        extra_meta={"catatan": "Daftar mentah kajian yang tersimpan di snapshot lokal."},
    )
