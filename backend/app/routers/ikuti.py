"""Ikuti tempat: cocokkan titik ke desa, riwayat notifikasi, langganan Web Push.

Daftar tempat dan nama buatan warga ("Rumah", "Rumah Ibu") disimpan di perangkat warga.
Server hanya menerima kode desa; koordinat titik tidak disimpan.
"""
from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .. import config, db
from ..normalize import envelope, iso
from ..services import push
from ..services.kajian import haversine_km

router = APIRouter(prefix="/api", tags=["ikuti-tempat"])

MAKS_TEMPAT = 5
JARAK_COCOK_KM = 3.0
POLA_KODE = r"^[0-9.]{4,20}$"


class CocokkanIn(BaseModel):
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    nama: str | None = Field(None, max_length=120)
    kabupaten: str | None = Field(None, max_length=120)


def _desa_keluar(desa: dict[str, Any], cara: str, jarak: float | None = None) -> dict[str, Any]:
    return {
        "kode": desa["kode"],
        "nama": desa.get("nama"),
        "kecamatan": desa.get("kecamatan"),
        "kabupaten": desa.get("kabupaten"),
        "cara": cara,
        "jarak_km": round(jarak, 2) if jarak is not None else None,
    }


@router.post("/ikuti/cocokkan")
async def cocokkan_desa(body: CocokkanIn) -> dict[str, Any]:
    """Cari kode desa untuk titik Lembar Desa: nama+kabupaten dulu, lalu desa terdekat ≤ 3 km."""
    nama = re.sub(r"\s*\([^)]*\)\s*$", "", (body.nama or "").strip())  # buang "(titik perkiraan)"
    for awalan in ("Desa ", "Kelurahan "):
        nama = nama.removeprefix(awalan)
    if nama and body.kabupaten:
        calon = db.desa_by_nama(nama, body.kabupaten.strip().removeprefix("Kabupaten "))
        if len(calon) == 1:
            return envelope({"desa": _desa_keluar(calon[0], "nama")}, source_label="Kode wilayah Kemendagri (dataset lokal)")
    if body.lat is not None and body.lon is not None:
        terbaik: tuple[float, dict[str, Any]] | None = None
        for desa in db.desa_berkoordinat():
            jarak = haversine_km(body.lat, body.lon, float(desa["lat"]), float(desa["lon"]))
            if terbaik is None or jarak < terbaik[0]:
                terbaik = (jarak, desa)
        if terbaik and terbaik[0] <= JARAK_COCOK_KM:
            return envelope(
                {"desa": _desa_keluar(terbaik[1], "terdekat", terbaik[0])},
                source_label="Kode wilayah Kemendagri (dataset lokal)",
            )
    return envelope(
        {
            "desa": None,
            "pesan": "Titik ini belum bisa dicocokkan dengan desa di data Lensa. Cari tempat lewat nama desanya.",
        }
    )


@router.get("/tinjauan")
async def tinjauan_publik(
    desa: str = Query(..., description="Kode desa dipisah koma, maksimal 5"),
    limit: int = Query(30, ge=1, le=100),
) -> dict[str, Any]:
    """Status tinjauan BPBD dan riwayat notifikasi untuk tempat yang diikuti (tanpa nama petugas)."""
    kode_list = [k.strip() for k in desa.split(",") if k.strip()][:MAKS_TEMPAT]
    if any(not k.replace(".", "").isdigit() for k in kode_list):
        raise HTTPException(422, "Kode desa tidak sah.")
    terakhir = db.tinjauan_terakhir(kode_list)
    status = {
        kode: {
            "disetujui": iso(row["disetujui_at"]),
            "kabupaten": row.get("kabupaten"),
            "catatan": row.get("catatan"),
        }
        for kode, row in terakhir.items()
    }
    riwayat = [{**n, "dibuat": iso(n["dibuat_at"])} for n in db.daftar_notifikasi(kode_list, limit)]
    return envelope(
        {"status": status, "riwayat": riwayat},
        source_label="Persetujuan petugas BPBD di Lensa",
        extra_meta={"catatan": "Notifikasi hanya dibuat setelah petugas BPBD meninjau Lembar Desa."},
    )


@router.get("/push/kunci")
async def kunci_push() -> dict[str, Any]:
    return envelope({"aktif": push.aktif(), "kunci_publik": config.VAPID_PUBLIC_KEY if push.aktif() else None})


class KunciLangganan(BaseModel):
    p256dh: str = Field(..., min_length=40, max_length=200)
    auth: str = Field(..., min_length=10, max_length=100)


class LanggananIn(BaseModel):
    endpoint: str = Field(..., min_length=20, max_length=1000)
    keys: KunciLangganan
    desa: list[str] = Field(default_factory=list, max_length=MAKS_TEMPAT)


@router.post("/push/langganan")
async def simpan_langganan(body: LanggananIn) -> dict[str, Any]:
    if not push.aktif():
        raise HTTPException(503, "Web Push belum dikonfigurasi di server ini. Riwayat di aplikasi tetap berjalan.")
    if not push.endpoint_sah(body.endpoint):
        raise HTTPException(422, "Alamat langganan push tidak dikenali.")
    kode_list = list(dict.fromkeys(k.strip() for k in body.desa))
    if any(not re.match(POLA_KODE, k) for k in kode_list):
        raise HTTPException(422, "Kode desa tidak sah.")
    if not kode_list:
        db.hapus_langganan(body.endpoint)
        return envelope({"tersimpan": False, "jumlah_tempat": 0})
    db.simpan_langganan(body.endpoint, body.keys.p256dh, body.keys.auth, kode_list)
    return envelope({"tersimpan": True, "jumlah_tempat": len(kode_list)})


class BerhentiIn(BaseModel):
    endpoint: str = Field(..., min_length=20, max_length=1000)


@router.post("/push/berhenti")
async def berhenti_langganan(body: BerhentiIn) -> dict[str, Any]:
    return envelope({"dihapus": db.hapus_langganan(body.endpoint)})


@router.get("/laporan-bpbd/{laporan_id}")
async def laporan_bpbd(laporan_id: int) -> dict[str, Any]:
    """Laporan yang sudah disetujui BPBD. Draf yang belum disetujui atau ditolak tidak bisa dibaca publik."""
    draf = db.ambil_draf(laporan_id)
    if not draf or draf["status"] != "dikirim":
        raise HTTPException(404, "Laporan tidak ditemukan.")
    data = {
        "id": draf["id"],
        "jenis": draf["jenis"],
        "judul": draf["judul"],
        "nama_gunung": draf["nama_gunung"],
        "kode_gunung": draf["kode_gunung"],
        "tanggal_sumber": draf["tanggal_sumber"],
        "kutipan_pvmbg": draf["kutipan_pvmbg"],
        "kutipan_lama": draf["kutipan_lama"],
        "ringkasan": draf["ringkasan"],
        "instansi": draf["instansi"],
        "catatan_bpbd": draf["catatan_bpbd"],
        "disetujui": iso(draf["ditinjau_at"]),
        "desa": draf["desa_dikirim"],
    }
    return envelope(
        data,
        published_at=draf["tanggal_sumber"],
        derived=True,
        extra_meta={
            "label_turunan": config.DERIVED_LABEL,
            "catatan": "Kutipan PVMBG tampil apa adanya. Catatan BPBD ditulis petugas BPBD, bukan PVMBG dan bukan Lensa.",
        },
    )
