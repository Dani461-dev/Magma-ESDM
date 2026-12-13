"""Deteksi perubahan data PVMBG → draf laporan untuk petugas BPBD.

Sistem hanya MENYUSUN draf. Tidak ada yang terkirim ke warga sebelum petugas BPBD
membaca, menambahkan catatan, dan menyetujuinya (lihat routers/admin.py).

Sumber perubahan:
- rekomendasi: teks rekomendasi PVMBG berganti (riwayat versi yang sama dengan feed Atom);
- status: level gunung api berubah (hanya dari status terverifikasi, bukan mode beku).

Kutipan PVMBG disimpan apa adanya. Ringkasan perubahan adalah informasi turunan Lensa.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any

from .. import config, db
from ..status import merge_volcanoes
from .kajian import haversine_km
from .rekomendasi import extract_structured, hash_text, normalize_text
from .riwayat import kode_arsip, susun_riwayat

log = logging.getLogger(__name__)

RADIUS_MIN_KM = 5.0
RADIUS_MAKS_KM = 30.0
RADIUS_CADANGAN_KM = 15.0
TAMBAHAN_RADIUS_KM = 5.0


def gunung_tersimpan() -> dict[str, dict[str, Any]]:
    """Daftar gunung dari cache MAGMA terakhir (koordinat, kabupaten, status)."""
    daftar = db.latest_response("/api/v2/volcano/list", "{}")
    tanggal = db.latest_response("/api/v2/volcano/list/status-date", "{}")
    if not daftar or not tanggal:
        return {}
    try:
        merged, _ = merge_volcanoes(daftar["data"], tanggal["data"])
    except Exception:  # noqa: BLE001 - bentuk cache tak terduga: lewati saja
        return {}
    return {str(g.get("kode") or "").upper(): g for g in merged if g.get("kode")}


def radius_terdampak(teks: str | None) -> float:
    """Jarak terjauh yang disebut rekomendasi + 5 km, dibatasi 5–30 km."""
    if not teks:
        return RADIUS_CADANGAN_KM
    jarak = [j.get("km") for j in (extract_structured(teks).get("jarak_km") or []) if j.get("km")]
    if not jarak:
        return RADIUS_CADANGAN_KM
    return max(RADIUS_MIN_KM, min(RADIUS_MAKS_KM, max(jarak) + TAMBAHAN_RADIUS_KM))


def _kabupaten_sama(a: str | None, b: str | None) -> bool:
    bersih = lambda s: (s or "").lower().removeprefix("kabupaten ").removeprefix("kota ").strip()  # noqa: E731
    return bool(bersih(a)) and bersih(a) == bersih(b)


kabupaten_sama = _kabupaten_sama


kabupaten_sama = _kabupaten_sama


def desa_terdampak(gunung: dict[str, Any] | None, radius_km: float) -> list[dict[str, Any]]:
    """Usulan desa: dalam radius dari puncak, atau diikuti warga di kabupaten yang sama."""
    if not gunung:
        return []
    hasil: dict[str, dict[str, Any]] = {}
    lat, lon = gunung.get("lat"), gunung.get("lon")
    if lat is not None and lon is not None:
        for desa in db.desa_berkoordinat():
            jarak = haversine_km(float(lat), float(lon), float(desa["lat"]), float(desa["lon"]))
            if jarak <= radius_km:
                hasil[desa["kode"]] = {
                    "kode": desa["kode"],
                    "nama": desa["nama"],
                    "kecamatan": desa.get("kecamatan"),
                    "kabupaten": desa.get("kabupaten"),
                    "alasan": f"±{jarak:.0f} km dari puncak",
                    "jarak_km": round(jarak, 1),
                }
    for kode in db.desa_diikuti():
        if kode in hasil:
            hasil[kode]["alasan"] += ", diikuti warga"
            continue
        desa = db.get_desa(kode)
        if desa and _kabupaten_sama(desa.get("kabupaten"), gunung.get("kabupaten")):
            hasil[kode] = {
                "kode": kode,
                "nama": desa["nama"],
                "kecamatan": desa.get("kecamatan"),
                "kabupaten": desa.get("kabupaten"),
                "alasan": "diikuti warga, kabupaten yang sama",
                "jarak_km": None,
            }
    return sorted(hasil.values(), key=lambda d: (d["jarak_km"] is None, d["jarak_km"] or 0, d["nama"] or ""))


def _laporan_per_gunung() -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in db.all_rekomendasi_versi():
        grouped.setdefault(str(row.get("kode") or "").upper(), []).append(
            {"rekomendasi": row.get("teks"), "tanggal": row.get("tanggal"), "noticenumber": row.get("noticenumber")}
        )
    for kode in kode_arsip():
        grouped.setdefault(kode.upper(), [])
    for daftar in grouped.values():
        daftar.sort(key=lambda r: (str(r.get("tanggal") or ""), str(r.get("noticenumber") or "")))
    return grouped


def draf_rekomendasi(sejak: str, gunung: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    drafs = []
    for kode, laporan in _laporan_per_gunung().items():
        riwayat = susun_riwayat(kode, laporan)
        baru, lama = riwayat.get("masa_sekarang"), riwayat.get("masa_sebelumnya")
        if not baru or not lama or str(baru.get("mulai_tanggal") or "") < sejak:
            continue
        g = gunung.get(kode) or {}
        nama = g.get("nama") or kode
        versi_baru = next((v for v in riwayat["versi"] if v.get("berlaku_sekarang")), None) or {}
        perubahan = versi_baru.get("perubahan") or {}
        ringkasan = list(perubahan.get("ringkasan") or [])
        if not ringkasan:
            ringkasan = [f"Kalimat baru: {k}" for k in (perubahan.get("ditambah") or [])[:3]]
            ringkasan += [f"Kalimat yang tidak ada lagi: {k}" for k in (perubahan.get("dihapus") or [])[:2]]
        drafs.append(
            {
                "kunci": f"rek:{kode}:{hash_text(normalize_text(baru['teks']))[:16]}",
                "jenis": "rekomendasi",
                "kode_gunung": kode,
                "nama_gunung": nama,
                "kabupaten_gunung": g.get("kabupaten"),
                "judul": f"Rekomendasi PVMBG untuk Gunung {nama} berubah",
                "kutipan_pvmbg": baru["teks"],
                "kutipan_lama": lama["teks"],
                "ringkasan": ringkasan,
                "tanggal_sumber": baru.get("mulai_tanggal"),
                "desa": desa_terdampak(g, radius_terdampak(baru["teks"])),
            }
        )
    return drafs


def draf_status(gunung: dict[str, dict[str, Any]], terverifikasi: bool) -> list[dict[str, Any]]:
    """Bandingkan level dengan pembacaan sebelumnya. Pembacaan pertama hanya menjadi acuan."""
    if not terverifikasi:
        return []
    drafs = []
    for kode, g in gunung.items():
        level, teks = g.get("level"), g.get("statusText")
        if level is None or not teks:
            continue
        kunci_meta = f"deteksi:status:{kode}"
        sebelum = db.get_meta(kunci_meta)
        db.set_meta(kunci_meta, f"{level}|{teks}")
        if sebelum is None:
            continue
        level_lama, _, teks_lama = sebelum.partition("|")
        if str(level_lama) == str(level):
            continue
        nama = g.get("nama") or kode
        naik = int(level) > int(level_lama or 0)
        drafs.append(
            {
                "kunci": f"status:{kode}:{level}:{g.get('statusDate') or dt.date.today().isoformat()}",
                "jenis": "status",
                "kode_gunung": kode,
                "nama_gunung": nama,
                "kabupaten_gunung": g.get("kabupaten"),
                "judul": f"Status Gunung {nama} {'naik' if naik else 'turun'} menjadi {teks}",
                "kutipan_pvmbg": f"Status Gunung {nama}: {teks}",
                "kutipan_lama": f"Status sebelumnya: {teks_lama}",
                "ringkasan": [],
                "tanggal_sumber": g.get("statusDate"),
                "desa": desa_terdampak(g, RADIUS_CADANGAN_KM),
            }
        )
    return drafs


def periksa(*, terverifikasi: bool = False, hari: int | None = None) -> dict[str, int]:
    """Susun draf untuk perubahan baru. Draf yang sudah ada (kunci sama) tidak dibuat ulang."""
    sejak = (dt.date.today() - dt.timedelta(days=hari or config.DETEKSI_HARI)).isoformat()
    gunung = gunung_tersimpan()
    calon = draf_rekomendasi(sejak, gunung) + draf_status(gunung, terverifikasi)
    baru = sum(1 for d in calon if db.simpan_draf(d))
    if baru:
        log.info("deteksi: %s draf baru untuk petugas BPBD", baru)
    return {"diperiksa": len(calon), "draf_baru": baru}
