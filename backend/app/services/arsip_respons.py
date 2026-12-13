"""Isi cache respons API dari arsip bawaan repo bila belum ada data.

Tanpa ini, server baru (database kosong) yang tidak bisa login ke MAGMA tidak punya data sama
sekali. Arsip dimuat dengan waktu ambil aslinya, sehingga aplikasi memberi label "Data per ..."
dan tidak berpura-pura bahwa data itu baru. Respons yang sudah ada di database tidak ditimpa.
"""

from __future__ import annotations

import gzip
import json
import logging
import shutil
from pathlib import Path

from .. import config, db

log = logging.getLogger(__name__)

ARSIP_PATH = Path(config.BACKEND_DIR) / "seed" / "arsip_respons.json.gz"
# Arsip tim data (kajian, gazetir desa, fasilitas, riwayat SOP) tanpa tabel log mentah.
DATA_ARSIP_PATH = Path(config.BACKEND_DIR) / "seed" / "snapshot_data.sqlite.gz"


def bongkar_data_arsip() -> bool:
    """Bongkar arsip data tim data ke VERSI_DB_PATH bila file itu belum ada (mis. server baru)."""
    tujuan = Path(config.VERSI_DB_PATH)
    if tujuan.exists() or not DATA_ARSIP_PATH.is_file():
        return False
    try:
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        sementara = tujuan.with_suffix(".tmp")
        with gzip.open(DATA_ARSIP_PATH, "rb") as asal, open(sementara, "wb") as keluar:
            shutil.copyfileobj(asal, keluar)
        sementara.replace(tujuan)
    except OSError as exc:
        log.warning("arsip data tidak bisa dibongkar: %s", exc)
        return False
    return True


def muat() -> int:
    if not ARSIP_PATH.is_file():
        return 0
    try:
        with gzip.open(ARSIP_PATH, "rt", encoding="utf-8") as f:
            baris = json.load(f)
    except (OSError, ValueError) as exc:
        log.warning("arsip respons tidak terbaca: %s", exc)
        return 0
    return db.seed_responses(baris)
