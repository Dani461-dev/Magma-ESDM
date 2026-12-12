from __future__ import annotations

import datetime as dt
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from .. import config, db
from ..normalize import envelope, iso
from ..services.rekomendasi import (
    build_versions,
    normalize_text,
    summary,
    versions_from_rows,
)
from ..services.cek_sop import RiwayatTidakAda, cek_sop, daftar_arsip
from ..services.var_history import fetch_var_items

router = APIRouter(prefix="/api/rekomendasi", tags=["rekomendasi"])


def _range(start_date: str | None, end_date: str | None) -> tuple[str, str]:
    today = dt.date.today()
    start = start_date or (today - dt.timedelta(days=90)).isoformat()
    # Upstream rejects end_date == today (422) until the day settles.
    end = end_date or (today - dt.timedelta(days=1)).isoformat()
    return start, end


async def _sync(code: str, start: str, end: str, max_pages: int) -> dict[str, Any]:
    result = await fetch_var_items(code, start, end, max_pages)
    versions = build_versions(result["items"], fallback_code=code)
    for version in versions:
        normalized = normalize_text(version["teks"])
        db.upsert_rekomendasi(
            version["kode"],
            version["noticenumber"],
            version["tanggal"],
            version["teks"],
            normalized,
            version["hash"],
            version["fields"],
            result["fetched_at"],
        )
    return result


@router.get("/arsip")
async def arsip_versi() -> dict[str, Any]:
    """Gunung yang bisa dicek lewat Cek SOP. Didaftarkan sebelum /{kode} agar tidak tertangkap."""
    return envelope(daftar_arsip(), derived=True)


@router.get("/{kode}")
async def get_rekomendasi(
    kode: str,
    start_date: str | None = None,
    end_date: str | None = None,
    max_pages: int = Query(3, ge=1, le=25),
) -> dict[str, Any]:
    start, end = _range(start_date, end_date)
    result = await _sync(kode, start, end, max_pages)
    rows = db.list_rekomendasi_versi(kode.upper()) or db.list_rekomendasi_versi(kode)
    versions = versions_from_rows(rows)
    latest = versions[-1] if versions else None
    data = {
        "kode": kode.upper(),
        "rentang": {
            "diminta_mulai": start,
            "diminta_selesai": result["requested_end_date"],
            "dipakai_selesai": result["end_date"],
        },
        "ringkasan": summary(versions),
        "versi": list(reversed(versions)),
        "terkini": latest,
        "catatan": (
            "Versi dan field adalah informasi turunan Lensa; teks rekomendasi asli "
            "selalu disertakan."
        ),
    }
    return envelope(
        data,
        fetched_at=result["fetched_at"],
        is_stale=result["is_stale"],
        derived=True,
        extra_meta={"label_turunan": config.DERIVED_LABEL},
    )


@router.get("/{kode}/sejak")
async def sejak_sop(
    kode: str,
    tanggal: dt.date = Query(..., description="Tanggal SOP disahkan, format YYYY-MM-DD"),
) -> dict[str, Any]:
    """Cek SOP: versi rekomendasi yang berlaku pada `tanggal` dan perubahan sejak itu.

    Dihitung dari arsip versi Lensa; tidak memanggil API MAGMA.
    """
    if tanggal > dt.date.today():
        raise HTTPException(status_code=422, detail="Tanggal SOP tidak boleh di masa depan")
    try:
        hasil = cek_sop(kode, tanggal)
    except RiwayatTidakAda as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    fetched = hasil.pop("_fetched_at", None)
    try:
        fetched_ts = dt.datetime.fromisoformat(fetched).timestamp() if fetched else None
    except ValueError:
        fetched_ts = None
    terkini = hasil["terkini"]
    return envelope(
        hasil,
        fetched_at=fetched_ts,
        published_at=terkini.get("terakhir_tanggal"),
        derived=True,
        extra_meta={
            "label_turunan": config.DERIVED_LABEL,
            "catatan": "Jumlah perubahan dan angka jarak adalah hitungan Lensa dari arsip versi; teks rekomendasi selalu asli.",
        },
    )


@router.get("/{kode}/terkini.json")
async def latest_json(
    kode: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    start, end = _range(start_date, end_date)
    await _sync(kode, start, end, 1)
    rows = db.list_rekomendasi_versi(kode.upper())
    if not rows:
        raise HTTPException(
            status_code=404, detail="Belum ada rekomendasi tersimpan untuk gunung ini"
        )
    latest = versions_from_rows(rows)[-1]
    return {
        "kode": kode.upper(),
        "noticenumber": latest["noticenumber"],
        "tanggal": latest["tanggal"],
        "teks": latest["teks"],
        "fields": latest["fields"],
        "sumber": config.SOURCE,
        "diterbitkan": latest["tanggal"],
        "diambil": iso(rows[-1].get("fetched_at")),
        "kedaluwarsa": False,
        "turunan": True,
        "label_turunan": config.DERIVED_LABEL,
        "disclaimer": config.DISCLAIMER,
    }
