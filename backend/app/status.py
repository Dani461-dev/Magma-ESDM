from __future__ import annotations

import re
import time
from typing import Any

from . import config, db
from .gateway import gateway
from .normalize import iso


def _norm(name: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


def merge_volcanoes(
    volcanoes: list[dict[str, Any]], status_date: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    groups = status_date.get("latest") if isinstance(status_date, dict) else None
    lookup: dict[str, dict[str, Any]] = {}
    for group in groups or []:
        for item in group.get("daftar_gunungapi") or []:
            if isinstance(item, dict):
                name, date = item.get("name"), item.get("date")
            else:
                name, date = str(item), None
            lookup[_norm(name)] = {
                "level": group.get("level"),
                "statusText": group.get("status"),
                "date": date,
            }

    merged: list[dict[str, Any]] = []
    for volcano in volcanoes or []:
        if not isinstance(volcano, dict):
            continue
        info = lookup.get(_norm(volcano.get("ga_nama_gapi"))) or {}
        merged.append(
            {
                "kode": volcano.get("ga_code"),
                "code": volcano.get("ga_code"),
                "smithsonian_id": volcano.get("smithsonian_id"),
                "nama": volcano.get("ga_nama_gapi"),
                "name": volcano.get("ga_nama_gapi"),
                "provinsi": volcano.get("ga_prov_gapi"),
                "kabupaten": volcano.get("ga_kab_gapi"),
                "elevasi": volcano.get("ga_elev_gapi"),
                "lon": volcano.get("ga_lon_gapi"),
                "lat": volcano.get("ga_lat_gapi"),
                "level_numerik": volcano.get("ga_status"),
                "level": info.get("level"),
                "status_teks": info.get("statusText"),
                "statusText": info.get("statusText"),
                "status_tanggal": info.get("date"),
                "statusDate": info.get("date"),
                "has_vona": volcano.get("has_vona"),
                "url": volcano.get("url"),
            }
        )
    merged.sort(key=lambda item: (item.get("level") or 99, item.get("nama") or ""))
    return merged, (groups or [])


def _credential_state() -> dict[str, Any]:
    return gateway.token_status()


async def status_payload(*, force: bool = False) -> dict[str, Any]:
    ttl = 0 if force else 60
    try:
        volcanoes = await gateway.fetch_json("/api/v2/volcano/list", ttl=ttl)
        status_date = await gateway.fetch_json("/api/v2/volcano/list/status-date", ttl=ttl)
    except Exception as exc:  # noqa: BLE001 - fall back to any cached snapshot
        cached = db.find_cached_prefix("/api/v2/volcano/list")
        groups = []
        if cached and isinstance(cached.get("data"), dict):
            groups = cached["data"].get("latest") or []
        return {
            "mode": "beku" if cached else "error",
            "terverifikasi": False,
            "pesan": config.STATUS_UNVERIFIED,
            "error": str(exc),
            "ringkasan": groups,
            "gunung": [],
            "ambil_terakhir": iso(cached["fetched_at"]) if cached else None,
            "umur_detik": None,
            "fetched_at": cached["fetched_at"] if cached else None,
            "is_stale": True,
            "snapshot": bool(cached),
        }

    merged, groups = merge_volcanoes(volcanoes["data"], status_date["data"])
    fetched_at = max(volcanoes["fetched_at"], status_date["fetched_at"])
    age = max(0.0, time.time() - fetched_at)
    stale = bool(volcanoes["is_stale"] or status_date["is_stale"])
    creds = _credential_state()
    within_window = age <= config.FREEZE_MAX_AGE_MIN * 60

    if stale and not creds.get("hasCredentials"):
        mode = "beku"
        verified = False
    elif stale or not within_window:
        mode = "cache"
        verified = False
    else:
        mode = "live"
        verified = True

    # Status yang tidak bisa diverifikasi tetap ditampilkan sebagai data lama, bukan disembunyikan.
    # Penanda status_usang membuat frontend memberi peringatan "data berhenti pada pukul ...".
    if not verified and mode != "beku":
        for item in merged:
            item["status_usang"] = True

    snapshot_label = None
    if mode == "beku":
        snapshot_label = config.SNAPSHOT_BANNER.format(waktu=iso(fetched_at))

    return {
        "mode": mode,
        "terverifikasi": verified,
        "pesan": None if verified else config.STATUS_UNVERIFIED,
        "snapshot_label": snapshot_label,
        "ringkasan": groups,
        "gunung": merged,
        "ambil_terakhir": iso(fetched_at),
        "umur_detik": int(age),
        "fetched_at": fetched_at,
        "is_stale": stale or not within_window,
        "snapshot": mode == "beku",
    }


async def status_one(kode: str) -> dict[str, Any] | None:
    payload = await status_payload()
    target = (kode or "").upper()
    for item in payload.get("gunung", []):
        if str(item.get("kode") or "").upper() == target:
            return item
    return None
