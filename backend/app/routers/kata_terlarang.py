from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter

from .. import config
from ..normalize import envelope, iso
from ..services.kata_terlarang import FORBIDDEN_TERMS, LEVEL_TERMS, scan_many

router = APIRouter(prefix="/api", tags=["kata-terlarang"])

# Teks naratif yang dihasilkan Lensa sendiri (bukan kutipan MAGMA/PVMBG).
_GENERATED_TEXTS: tuple[tuple[str, str], ...] = (
    ("label_turunan", config.DERIVED_LABEL),
    ("status_tidak_terverifikasi", config.STATUS_UNVERIFIED),
    ("banner_snapshot", config.SNAPSHOT_BANNER.format(waktu="[waktu]")),
    (
        "feed_subtitle",
        "Informasi turunan Lensa, bukan informasi resmi PVMBG.",
    ),
    (
        "feed_summary_template",
        "Perubahan rekomendasi {kode}. Ditambahkan: {ditambahkan} Dihapus: {dihapus}",
    ),
    (
        "lembar_desa_catatan",
        "Lembar ini bukan peringatan resmi PVMBG. Zona dan rekomendasi dikutip apa "
        "adanya; tidak ada kesimpulan aman/tidak aman. Cek MAGMA untuk informasi terkini.",
    ),
    (
        "lembar_perubahan_catatan",
        "Cek MAGMA untuk status dan rekomendasi terkini.",
    ),
    (
        "rekomendasi_catatan",
        "Versi dan field adalah informasi turunan Lensa; teks rekomendasi asli selalu "
        "disertakan.",
    ),
    (
        "kajian_catatan",
        "Kategori adalah bantu Lensa, bukan klasifikasi resmi PVMBG.",
    ),
    (
        "fasilitas_label",
        "Data fasilitas dari OpenStreetMap, mungkin tidak lengkap.",
    ),
)

@router.get("/kata-terlarang")
async def kata_terlarang() -> dict[str, Any]:
    report = scan_many(list(_GENERATED_TEXTS), allow_levels=True)
    return envelope(
        {
            **report,
            "diperiksa": iso(time.time()),
            "jumlah_teks": len(_GENERATED_TEXTS),
            "daftar_kata": list(FORBIDDEN_TERMS),
            "daftar_level": list(LEVEL_TERMS),
            "kebijakan": (
                "Kutipan asli MAGMA/PVMBG selalu dikecualikan. Pemeriksa ini hanya "
                "menjalar teks yang dihasilkan Lensa."
            ),
        },
        fetched_at=time.time(),
        derived=True,
    )
