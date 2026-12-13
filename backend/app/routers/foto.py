"""Foto pengamatan visual terbaru dari laporan VAR PVMBG, lewat proxy Lensa.

Browser tidak memanggil server ESDM langsung (Panduan §8). Endpoint hanya menerima
kode gunung; URL foto diambil dari laporan VAR terakhir dan hanya diizinkan dari
domain ESDM. Foto disimpan di disk sehingga setiap foto hanya diambil sekali.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from .. import config
from ..gateway import GatewayError, gateway
from ..normalize import envelope

router = APIRouter(prefix="/api/foto-pengamatan", tags=["foto"])

_KODE_RE = re.compile(r"^[A-Za-z]{2,5}$")
_HOST_DIIZINKAN = {"magma.vsi.esdm.go.id", "vsi.esdm.go.id", "magma.esdm.go.id"}
_BATAS_BYTE = 5 * 1024 * 1024
_EKSTENSI = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
FOTO_DIR = Path(config.DATA_DIR) / "foto_pengamatan"


_MAKS_KANDIDAT = 8
_GAGAL: set[str] = set()  # URL foto yang tidak ada di MAGMA; tidak dicoba ulang selama proses hidup


def _items(result: dict[str, Any]) -> list[dict[str, Any]]:
    raw = result.get("data")
    return raw if isinstance(raw, list) else (raw or {}).get("data") or []


def _kandidat_dari(item: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    gunung = (item or {}).get("gunung_api") or {}
    laporan = (item or {}).get("laporan_terakhir") or {}
    return {
        "foto_url": ((laporan.get("visual") or {}).get("foto") or "").strip(),
        "tanggal": laporan.get("tanggal"),
        "noticenumber": laporan.get("noticenumber"),
        "nama": gunung.get("nama") or gunung.get("name"),
        "fetched_at": result.get("fetched_at"),
        "is_stale": bool(result.get("is_stale")),
    }


async def _terbaru(kode: str) -> dict[str, Any] | None:
    terbaru = await gateway.fetch_json("/api/v2/volcano/var", ttl=300)
    for item in _items(terbaru):
        gunung = (item or {}).get("gunung_api") or {}
        if str(gunung.get("code") or gunung.get("kode") or "").upper() == kode:
            return _kandidat_dari(item, terbaru)
    return None


async def _riwayat(kode: str) -> list[dict[str, Any]]:
    """Laporan sebelumnya; hanya dipanggil bila foto terbaru tidak ada (hemat kuota API)."""
    try:
        riwayat = await gateway.fetch_json(f"/api/v2/volcano/var/{kode}", {"page": 1}, ttl=600)
    except GatewayError:
        return []
    return [_kandidat_dari(item, riwayat) for item in _items(riwayat)]


def _url_sah(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in _HOST_DIIZINKAN


def _cache_path(kode: str, url: str) -> Path | None:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    for ext in _EKSTENSI.values():
        path = FOTO_DIR / f"{kode}-{digest}.{ext}"
        if path.exists():
            return path
    return None


async def _ambil(kode: str, url: str) -> Path:
    cached = _cache_path(kode, url)
    if cached:
        return cached
    try:
        async with httpx.AsyncClient(timeout=config.FETCH_TIMEOUT, follow_redirects=False) as client:
            resp = await client.get(url, headers={"Accept": "image/*"})
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Foto pengamatan tidak dapat diambil dari MAGMA.") from exc
    ctype = (resp.headers.get("content-type") or "").split(";")[0].strip().lower()
    if resp.status_code != 200 or ctype not in _EKSTENSI or len(resp.content) > _BATAS_BYTE:
        raise HTTPException(status_code=502, detail="Foto pengamatan tidak tersedia di MAGMA.")
    FOTO_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    path = FOTO_DIR / f"{kode}-{digest}.{_EKSTENSI[ctype]}"
    path.write_bytes(resp.content)
    return path


async def _coba(kode: str, info: dict[str, Any]) -> Path | None:
    url = info["foto_url"]
    if not url or not _url_sah(url) or url in _GAGAL:
        return None
    try:
        return await _ambil(kode, url)
    except HTTPException:
        _GAGAL.add(url)
        return None


async def _foto_tersedia(kode: str) -> tuple[Path, dict[str, Any]]:
    """Foto pengamatan terbaru yang benar-benar ada di MAGMA, beserta laporan asalnya."""
    if not _KODE_RE.match(kode):
        raise HTTPException(status_code=422, detail="Kode gunung tidak valid")
    kode = kode.upper()
    try:
        terbaru = await _terbaru(kode)
    except GatewayError as exc:
        raise HTTPException(status_code=503, detail="Laporan MAGMA belum dapat diperiksa.") from exc
    if terbaru is None:
        raise HTTPException(status_code=404, detail="Gunung tidak ditemukan di laporan MAGMA.")
    path = await _coba(kode, terbaru)
    if path:
        return path, terbaru
    dicoba = {terbaru["foto_url"]}
    for info in (await _riwayat(kode))[:_MAKS_KANDIDAT]:
        if info["foto_url"] in dicoba:
            continue
        dicoba.add(info["foto_url"])
        path = await _coba(kode, info)
        if path:
            return path, info
    raise HTTPException(status_code=404, detail="Foto pengamatan belum tersedia untuk laporan terbaru gunung ini.")


# Pola alamat foto di laporan VAR. Hanya dua bentuk ini yang diteruskan (bukan proxy terbuka).
_POLA_BERKAS = (
    re.compile(r"^https://magma\.vsi\.esdm\.go\.id/img/ga/[A-Z]{2,5}/[A-Z]{2,5}\d{12}\.(png|jpe?g)$"),
    re.compile(r"^https://vsi\.esdm\.go\.id/data/api/files/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"),
)


@router.get("/berkas")
async def foto_berkas(url: str = Query(..., max_length=200)) -> Response:
    """Foto dari satu laporan VAR tertentu (dipakai halaman laporan dan daftar)."""
    if not any(p.match(url) for p in _POLA_BERKAS):
        raise HTTPException(status_code=400, detail="Alamat foto tidak diizinkan.")
    if url in _GAGAL:
        raise HTTPException(status_code=404, detail="Foto pengamatan tidak tersedia di MAGMA.")
    try:
        path = await _ambil("BERKAS", url)
    except HTTPException:
        _GAGAL.add(url)
        raise HTTPException(status_code=404, detail="Foto pengamatan tidak tersedia di MAGMA.") from None
    media = next(k for k, v in _EKSTENSI.items() if v == path.suffix.lstrip("."))
    return Response(
        content=path.read_bytes(),
        media_type=media,
        headers={"Cache-Control": "public, max-age=86400", "X-Data-Source": config.SOURCE, "X-Disclaimer": config.DISCLAIMER},
    )


@router.get("/{kode}/info")
async def foto_info(kode: str) -> dict[str, Any]:
    _path, info = await _foto_tersedia(kode)
    data = {
        "kode": kode.upper(),
        "nama": info["nama"],
        "waktu_laporan": info["tanggal"],
        "noticenumber": info["noticenumber"],
        "gambar": f"/api/foto-pengamatan/{kode.upper()}",
        "keterangan": "Foto pengamatan visual dari laporan aktivitas PVMBG, ditampilkan apa adanya.",
    }
    return envelope(
        data,
        fetched_at=info["fetched_at"],
        is_stale=info["is_stale"],
        published_at=info["tanggal"],
    )


@router.get("/{kode}")
async def foto(kode: str) -> Response:
    path, info = await _foto_tersedia(kode)
    ext = path.suffix.lstrip(".")
    media = next(k for k, v in _EKSTENSI.items() if v == ext)
    return Response(
        content=path.read_bytes(),
        media_type=media,
        headers={
            "Cache-Control": "public, max-age=1800",
            "X-Data-Source": config.SOURCE,
            "X-Foto-Waktu-Laporan": str(info["tanggal"] or ""),
            "X-Disclaimer": config.DISCLAIMER,
        },
    )
