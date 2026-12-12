from __future__ import annotations

import datetime as dt
import time
from typing import Any

from . import config


def iso(ts: float | int | str | None) -> str | None:
    if ts is None:
        return None
    if isinstance(ts, str):
        return ts
    return dt.datetime.fromtimestamp(float(ts), tz=dt.timezone.utc).isoformat()


def envelope(
    data: Any,
    *,
    fetched_at: float | None = None,
    published_at: str | None = None,
    is_stale: bool = False,
    derived: bool = False,
    snapshot: bool = False,
    verified: bool | None = None,
    source_label: str | None = None,
    disclaimer: str | None = None,
    extra_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    diambil = iso(fetched_at if fetched_at is not None else time.time())
    kedaluwarsa = bool(is_stale or snapshot)
    sumber = source_label or config.SOURCE
    disc = disclaimer or config.DISCLAIMER
    meta: dict[str, Any] = {
        # v3.5 contract keys (Bagian 18)
        "sumber": sumber,
        "diterbitkan": published_at,
        "diambil": diambil,
        "kedaluwarsa": kedaluwarsa,
        "turunan": bool(derived),
        "disclaimer": disc,
        # legacy keys kept so the existing frontend keeps working
        "source": sumber,
        "publishedAt": published_at,
        "fetchedAt": diambil,
        "isStale": kedaluwarsa,
        "derived": bool(derived),
    }
    if derived:
        meta["derivedLabel"] = config.DERIVED_LABEL
        meta["label_turunan"] = config.DERIVED_LABEL
    if snapshot:
        meta["snapshot"] = True
        meta["snapshotLabel"] = (
            "Data beku; akses API kompetisi telah berakhir. Bukan kondisi terkini."
        )
    if verified is not None:
        meta["terverifikasi"] = bool(verified)
    if extra_meta:
        meta.update(extra_meta)
    return {"data": data, "meta": meta}
