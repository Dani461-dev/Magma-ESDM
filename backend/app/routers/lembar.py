from __future__ import annotations

import datetime as dt
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .. import config
from ..normalize import envelope
from ..services.lembar import data_lembar_desa, data_lembar_perubahan
from ..services.recommendation import _diff
from ..services.rekomendasi import extract_structured
from ..services.riwayat import ringkasan_ubah, susun_riwayat
from ..services.var_history import fetch_var_items

router = APIRouter(prefix="/api", tags=["lembar"])

class LembarTitikIn(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    nama: str | None = None
    kabupaten: str | None = None
    radius_kajian_km: float | None = Field(None, gt=0, le=100)
    radius_fasilitas_km: float | None = Field(None, gt=0, le=50)

@router.post("/lembar-desa/titik")
async def lembar_desa_titik(body: LembarTitikIn) -> dict[str, Any]:
    data = await data_lembar_desa(
        body.lat,
        body.lon,
        nama=body.nama,
        kabupaten=body.kabupaten,
        radius_kajian_km=body.radius_kajian_km or config.KAJIAN_RADIUS_DEFAULT_KM,
        radius_fasilitas_km=body.radius_fasilitas_km or 5.0,
        base_url=config.PUBLIC_BASE_URL,
    )
    zona = data.get("zona_resmi") or {}
    lapisan = zona.get("lapisan") or []
    fetched = [item.get("diambil") for item in lapisan if item.get("diambil")]
    return envelope(
        data,
        fetched_at=max(fetched) if fetched else None,
        is_stale=any(item.get("is_stale") for item in lapisan),
        derived=True,
        extra_meta={
            "label": "Informasi turunan Lensa untuk titik ini, bukan informasi resmi PVMBG.",
        },
    )

@router.get("/lembar-perubahan/{kode}")
async def lembar_perubahan(
    kode: str,
    start_date: str | None = None,
    end_date: str | None = None,
    max_pages: int = Query(3, ge=1, le=25),
) -> dict[str, Any]:
    today = dt.date.today()
    start = start_date or (today - dt.timedelta(days=180)).isoformat()
    end = end_date or (today - dt.timedelta(days=1)).isoformat()
    result = await fetch_var_items(kode, start, end, max_pages)
    laporan = []
    nama = None
    for item in result["items"]:
        rep = (item or {}).get("laporan_terakhir") or {}
        nama = nama or ((item or {}).get("gunung_api") or {}).get("nama")
        laporan.append(
            {"rekomendasi": rep.get("rekomendasi"), "tanggal": rep.get("tanggal"), "noticenumber": rep.get("noticenumber")}
        )
    laporan.sort(key=lambda r: (str(r.get("tanggal") or ""), str(r.get("noticenumber") or "")))
    riwayat = susun_riwayat(kode, laporan)
    versions = []
    sebelum = None
    for masa in (riwayat["masa_sebelumnya"], riwayat["masa_sekarang"]):
        if not masa:
            continue
        d = _diff(sebelum, masa["teks"]) if sebelum else None
        versions.append(
            {
                "noticenumber": masa["mulai_noticenumber"],
                "tanggal": masa["mulai_tanggal"],
                "teks": masa["teks"],
                "fields": extract_structured(masa["teks"]),
                "diff": d or {"changed": False},
            }
        )
        sebelum = masa["teks"]
    data = data_lembar_perubahan(
        kode,
        versions,
        nama_gunung=nama,
        base_url=config.PUBLIC_BASE_URL,
    )
    ringkas = riwayat["ringkasan"]
    data["jumlah_versi"] = ringkas["jumlah_versi"]
    data["riwayat_dari"] = ringkas["dari_tanggal"]
    data["sumber_riwayat"] = riwayat["sumber"]
    lama_m, baru_m = riwayat["masa_sebelumnya"], riwayat["masa_sekarang"]
    if lama_m and baru_m:
        # Untuk warga: ringkasan jarak, arah, sungai, dan sasaran yang berubah.
        data["ringkasan_ubah"] = ringkasan_ubah(extract_structured(lama_m["teks"]), extract_structured(baru_m["teks"]))
    return envelope(
        data,
        fetched_at=result["fetched_at"],
        is_stale=result["is_stale"],
        derived=True,
        extra_meta={"label_turunan": config.DERIVED_LABEL},
    )
