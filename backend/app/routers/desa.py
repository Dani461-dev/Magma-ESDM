from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from .. import config, db
from ..normalize import envelope

router = APIRouter(prefix="/api/desa", tags=["desa"])


@router.get("")
async def search_desa(
    q: str = Query(..., min_length=1),
    limit: int = Query(config.DESA_LIMIT, ge=1, le=100),
) -> dict[str, Any]:
    query = q.strip()
    total = db.count_desa()
    rows = db.search_desa(query, limit) if total else []
    data: dict[str, Any] = {
        "kueri": query,
        "total_gazetir": total,
        "hasil": rows,
    }
    if total == 0:
        data["pesan"] = (
            "Gazetir desa (kode wilayah Kemendagri) belum diimpor. "
            "Jalankan scripts/import_desa.py dengan dataset berlisensi."
        )
    elif not rows:
        data["pesan"] = "Tidak ada desa/kecamatan yang cocok."
    return envelope(
        data,
        source_label="Kode wilayah Kemendagri (dataset lokal)",
        extra_meta={
            "catatan": "Pencarian desa memakai gazetir lokal; bukan data PVMBG.",
        },
    )
