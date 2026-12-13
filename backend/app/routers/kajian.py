from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .. import config, db
from ..normalize import envelope
from ..services.kajian import (
    category_summary,
    daftar_kabupaten,
    kajian_sekitar,
    kasus_serupa,
)

router = APIRouter(prefix="/api", tags=["kajian"])


class KajianSekitarIn(BaseModel):
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    radius_km: float = Field(config.KAJIAN_RADIUS_DEFAULT_KM, gt=0, le=50)
    kabupaten: str | None = Field(None, max_length=120)


@router.post("/kajian-sekitar")
async def kajian_sekitar_post(body: KajianSekitarIn) -> dict[str, Any]:
    """Dipakai frontend: koordinat di body, bukan di URL/log akses."""
    if (body.lat is None) != (body.lon is None) or (body.lat is None and not body.kabupaten):
        raise HTTPException(status_code=422, detail="Isi titik (lat dan lon) atau kabupaten.")
    return _kajian_sekitar(body.lat, body.lon, body.radius_km, body.kabupaten)


@router.get("/kajian-sekitar")
async def kajian_sekitar_endpoint(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(config.KAJIAN_RADIUS_DEFAULT_KM, gt=0, le=50),
) -> dict[str, Any]:
    return _kajian_sekitar(lat, lon, radius_km)


def _kajian_sekitar(
    lat: float | None, lon: float | None, radius_km: float, kabupaten: str | None = None
) -> dict[str, Any]:
    rows = kajian_sekitar(lat, lon, radius_km, kabupaten=kabupaten)
    total = db.count_kajian()
    data: dict[str, Any] = {
        "titik": {"lat": lat, "lon": lon} if lat is not None else None,
        "radius_km": radius_km,
        "kabupaten": kabupaten,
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


@router.get("/kajian/kabupaten")
async def kabupaten_kajian() -> dict[str, Any]:
    return envelope(
        {"kabupaten": daftar_kabupaten(), "total_kajian": db.count_kajian()},
        extra_meta={"catatan": "Kabupaten/kota yang punya kajian PVMBG tersimpan di Lensa."},
    )


@router.get("/kasus-mirip/{kajian_id}")
async def kasus_mirip(kajian_id: str) -> dict[str, Any]:
    target = db.get_kajian(kajian_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Kajian tidak ditemukan")
    hasil = kasus_serupa(kajian_id, top_n=3)
    data = {
        "kajian_id": kajian_id,
        "judul": target.get("judul"),
        "kasus_mirip": hasil["kasus"],
        "metode": hasil["metode"],
        "kode_metode": hasil["kode_metode"],
        "catatan": (
            "Kasus serupa dipilih otomatis oleh Lensa dan bukan klasifikasi resmi PVMBG. "
            "Rekomendasi di tempat lain belum tentu berlaku di lokasi ini."
        ),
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
