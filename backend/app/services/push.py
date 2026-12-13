"""Web Push untuk "Ikuti tempat".

Notifikasi hanya dibuat saat petugas BPBD menyetujui Lembar Desa, tidak pernah otomatis
dari data PVMBG. Riwayat notifikasi selalu tersimpan di aplikasi, jadi warga yang tidak
mengizinkan push tetap bisa membacanya.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any
from urllib.parse import urlparse

from .. import config, db

log = logging.getLogger(__name__)

# Server mengirim POST ke endpoint langganan. Supaya tidak bisa dipakai untuk
# memanggil alamat sembarang (SSRF), hanya layanan push browser yang dikenal yang diterima.
HOST_PUSH = (
    "fcm.googleapis.com",
    "android.googleapis.com",
    "updates.push.services.mozilla.com",
    "push.services.mozilla.com",
    "web.push.apple.com",
    "notify.windows.com",
    "push.apple.com",
)


def endpoint_sah(endpoint: str) -> bool:
    try:
        bagian = urlparse(endpoint)
    except ValueError:
        return False
    if bagian.scheme != "https" or not bagian.hostname or bagian.port not in (None, 443):
        return False
    host = bagian.hostname.lower()
    return any(host == h or host.endswith("." + h) for h in HOST_PUSH)


def _pustaka_ada() -> bool:
    try:
        import py_vapid  # noqa: F401
        import pywebpush  # noqa: F401
    except ImportError:
        log.warning("pywebpush belum terpasang (pip install -r requirements.txt); Web Push dimatikan.")
        return False
    return True


def aktif() -> bool:
    return bool(config.VAPID_PUBLIC_KEY and config.VAPID_PRIVATE_KEY) and _pustaka_ada()


def _kirim_satu(langganan: dict[str, Any], muatan: str) -> str:
    """Kembalikan 'terkirim', 'kedaluwarsa' (dihapus), atau 'gagal'."""
    from py_vapid import Vapid01
    from pywebpush import WebPushException, webpush

    try:
        webpush(
            subscription_info={
                "endpoint": langganan["endpoint"],
                "keys": {"p256dh": langganan["p256dh"], "auth": langganan["auth"]},
            },
            data=muatan,
            vapid_private_key=Vapid01.from_string(config.VAPID_PRIVATE_KEY),
            vapid_claims={"sub": config.VAPID_SUBJECT},
            ttl=86400,
            timeout=10,
        )
        return "terkirim"
    except WebPushException as exc:
        status = getattr(exc.response, "status_code", None)
        if status in (404, 410):
            db.hapus_langganan(langganan["endpoint"])
            return "kedaluwarsa"
        log.warning("Web Push gagal (HTTP %s)", status)
        return "gagal"
    except Exception:  # noqa: BLE001 - satu langganan rusak tidak boleh menghentikan yang lain
        log.warning("Web Push gagal", exc_info=True)
        return "gagal"


def _kirim_semua(desa_kode: str, notifikasi: dict[str, Any]) -> dict[str, int]:
    hasil = {"terkirim": 0, "kedaluwarsa": 0, "gagal": 0, "penerima": 0}
    if not aktif():
        return hasil
    muatan = json.dumps(
        {
            "judul": notifikasi["judul"],
            "isi": notifikasi["isi"],
            "url": notifikasi["url"],
            "tag": f"lensa-{desa_kode}",
        },
        ensure_ascii=False,
    )
    daftar = db.langganan_untuk_desa(desa_kode)
    hasil["penerima"] = len(daftar)
    for langganan in daftar:
        hasil[_kirim_satu(langganan, muatan)] += 1
    return hasil


def _kirim_banyak(muatan_per_desa: dict[str, str]) -> dict[str, int]:
    hasil = {"terkirim": 0, "kedaluwarsa": 0, "gagal": 0, "penerima": 0}
    if not aktif() or not muatan_per_desa:
        return hasil
    daftar = db.langganan_untuk_banyak_desa(list(muatan_per_desa))
    hasil["penerima"] = len(daftar)
    for langganan in daftar:
        hasil[_kirim_satu(langganan, muatan_per_desa[langganan["desa_kode"]])] += 1
    return hasil


async def kirim_ke_banyak_desa(notifikasi_per_desa: dict[str, dict[str, Any]]) -> dict[str, int]:
    """Satu notifikasi per perangkat, walau perangkat mengikuti beberapa desa terdampak."""
    muatan = {
        kode: json.dumps(
            {"judul": n["judul"], "isi": n["isi"], "url": n["url"], "tag": n.get("tag") or f"lensa-{kode}"},
            ensure_ascii=False,
        )
        for kode, n in notifikasi_per_desa.items()
    }
    return await asyncio.to_thread(_kirim_banyak, muatan)


async def kirim_untuk_desa(desa_kode: str, notifikasi: dict[str, Any]) -> dict[str, int]:
    return await asyncio.to_thread(_kirim_semua, desa_kode, notifikasi)
