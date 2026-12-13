"""Admin BPBD: akun per pegawai, satu dashboard per instansi.

Semua fungsi admin wajib login (Peraturan: tidak ada fungsi administrasi tanpa autentikasi).
Tidak ada siaran massal: satu persetujuan hanya memberi tahu pengikut desa yang dipilih,
dan hanya desa di wilayah (kabupaten) instansi petugas itu.

Peran:
- koordinator: semua yang bisa dilakukan petugas + mengelola akun pegawai instansinya;
- petugas: meninjau, menyetujui, dan menolak laporan.
"""
from __future__ import annotations

import datetime as dt
import sqlite3
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field

from .. import config, db
from ..normalize import envelope, iso
from ..services import admin_auth, push
from ..services.deteksi import kabupaten_sama

router = APIRouter(prefix="/api/admin", tags=["admin-bpbd"])

BULAN = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)
WIB = dt.timezone(dt.timedelta(hours=7))
POLA_USERNAME = r"^[a-z0-9._]{3,32}$"


def ip_klien(request: Request) -> str:
    if config.TRUST_PROXY:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            return xff.split(",")[-1].strip()
    return request.client.host if request.client else "tidak diketahui"


def _wajib_aktif() -> None:
    if not admin_auth.aktif():
        raise HTTPException(503, "Admin BPBD belum punya akun di server ini. Buat dengan scripts/buat_akun.py.")


def _token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        return ""
    return authorization[7:].strip()


def sesi_longgar(authorization: str | None = Header(None)) -> dict[str, Any]:
    """Sesi sah, termasuk akun yang masih wajib mengganti kata sandi sementaranya."""
    _wajib_aktif()
    sesi = admin_auth.sesi_dari_token(_token(authorization))
    if not sesi:
        raise HTTPException(401, "Sesi tidak berlaku atau sudah berakhir. Silakan masuk lagi.")
    return sesi


def petugas_masuk(sesi: dict[str, Any] = Depends(sesi_longgar)) -> dict[str, Any]:
    if sesi["wajib_ganti"]:
        raise HTTPException(403, "Ganti kata sandi sementara Anda dulu sebelum memakai dashboard.")
    return sesi


def koordinator(sesi: dict[str, Any] = Depends(petugas_masuk)) -> dict[str, Any]:
    if sesi["peran"] != "koordinator":
        raise HTTPException(403, "Hanya koordinator instansi yang boleh mengelola akun petugas.")
    return sesi


def _sesi_keluar(sesi: dict[str, Any]) -> dict[str, Any]:
    return {
        "petugas": sesi["petugas"],
        "nama": sesi["nama"],
        "username": sesi["username"],
        "instansi": sesi["instansi"],
        "kabupaten": sesi["kabupaten"],
        "peran": sesi["peran"],
        "wajib_ganti": bool(sesi["wajib_ganti"]),
        "kedaluwarsa": iso(sesi["kedaluwarsa_at"]),
    }


# ------------------------------------------------------------------ wilayah
def desa_di_wilayah(desa: dict[str, Any], sesi: dict[str, Any]) -> bool:
    return kabupaten_sama(desa.get("kabupaten"), sesi["kabupaten"])


def draf_terlihat(draf: dict[str, Any], sesi: dict[str, Any]) -> bool:
    """Draf yang menunggu terlihat oleh instansi yang wilayahnya terdampak; yang sudah ditinjau hanya oleh yang meninjau."""
    if draf["status"] != "menunggu":
        return draf.get("instansi_id") == sesi["instansi_id"]
    for token in (draf.get("kabupaten_gunung") or "").split(","):
        if kabupaten_sama(token, sesi["kabupaten"]):
            return True
    return any(kabupaten_sama(d.get("kabupaten"), sesi["kabupaten"]) for d in draf.get("desa") or [])


# -------------------------------------------------------------------- masuk
class MasukIn(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=256)


@router.get("/status")
async def status_admin() -> dict[str, Any]:
    return envelope({"aktif": admin_auth.aktif(), "push_aktif": push.aktif()})


@router.post("/masuk")
async def masuk(body: MasukIn, request: Request) -> dict[str, Any]:
    _wajib_aktif()
    ip = ip_klien(request)
    username = body.username.strip()[:64]
    sisa = admin_auth.terkunci(ip)
    if sisa:
        db.catat_audit("masuk_ditolak_terkunci", username, detail={"sisa_detik": sisa}, ip=ip)
        raise HTTPException(429, f"Terlalu banyak percobaan gagal. Coba lagi dalam {sisa // 60 + 1} menit.")
    akun = admin_auth.periksa_login(username, body.password)
    if not akun:
        admin_auth.catat_gagal(ip)
        db.catat_audit("masuk_gagal", username, ip=ip)
        raise HTTPException(401, "Nama pengguna atau kata sandi salah.")
    admin_auth.reset_gagal(ip)
    token, kedaluwarsa = admin_auth.buka_sesi(akun)
    db.catat_audit("masuk", admin_auth.label_petugas(akun), ip=ip, instansi_id=akun["instansi_id"])
    return envelope(
        {
            "token": token,
            "petugas": admin_auth.label_petugas(akun),
            "nama": akun["nama"],
            "username": akun["username"],
            "instansi": akun["instansi"],
            "kabupaten": akun["kabupaten"],
            "peran": akun["peran"],
            "wajib_ganti": bool(akun["wajib_ganti"]),
            "kedaluwarsa": iso(kedaluwarsa),
        }
    )


@router.post("/keluar")
async def keluar(
    request: Request,
    authorization: str | None = Header(None),
    sesi: dict[str, Any] = Depends(sesi_longgar),
) -> dict[str, Any]:
    admin_auth.tutup_sesi(_token(authorization))
    db.catat_audit("keluar", sesi["petugas"], ip=ip_klien(request), instansi_id=sesi["instansi_id"])
    return envelope({"keluar": True})


@router.get("/saya")
async def saya(sesi: dict[str, Any] = Depends(sesi_longgar)) -> dict[str, Any]:
    return envelope(_sesi_keluar(sesi))


class GantiSandiIn(BaseModel):
    sandi_lama: str = Field(..., min_length=1, max_length=256)
    sandi_baru: str = Field(..., min_length=1, max_length=256)


@router.post("/ganti-sandi")
async def ganti_sandi(
    body: GantiSandiIn,
    request: Request,
    authorization: str | None = Header(None),
    sesi: dict[str, Any] = Depends(sesi_longgar),
) -> dict[str, Any]:
    akun = db.get_akun(sesi["akun_id"])
    if not akun or not admin_auth.cocok(body.sandi_lama, akun["password_hash"]):
        raise HTTPException(401, "Kata sandi lama salah.")
    if body.sandi_baru == body.sandi_lama:
        raise HTTPException(422, "Kata sandi baru harus berbeda dari yang lama.")
    masalah = admin_auth.sandi_baru_sah(body.sandi_baru)
    if masalah:
        raise HTTPException(422, masalah)
    db.set_akun_sandi(akun["id"], admin_auth.buat_hash(body.sandi_baru), wajib_ganti=False)
    # Perangkat lain yang masih masuk dengan akun ini dikeluarkan.
    db.cabut_sesi_akun(akun["id"], kecuali_hash=admin_auth.hash_token(_token(authorization)))
    db.catat_audit("ganti_sandi", sesi["petugas"], ip=ip_klien(request), instansi_id=sesi["instansi_id"])
    return envelope({"diganti": True})


# ------------------------------------------------------------ kelola petugas
class PetugasBaruIn(BaseModel):
    nama: str = Field(..., min_length=2, max_length=80)
    username: str = Field(..., pattern=POLA_USERNAME)
    peran: str = Field("petugas", pattern="^(petugas|koordinator)$")


def _akun_keluar(a: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": a["id"],
        "username": a["username"],
        "nama": a["nama"],
        "peran": a["peran"],
        "aktif": bool(a["aktif"]),
        "wajib_ganti": bool(a["wajib_ganti"]),
        "terakhir_masuk": iso(a["terakhir_masuk_at"]),
    }


def _akun_instansi(akun_id: int, sesi: dict[str, Any]) -> dict[str, Any]:
    akun = db.get_akun(akun_id)
    # Akun instansi lain dijawab "tidak ditemukan" supaya keberadaannya tidak bocor.
    if not akun or akun["instansi_id"] != sesi["instansi_id"]:
        raise HTTPException(404, "Akun petugas tidak ditemukan di instansi Anda.")
    return akun


@router.get("/petugas")
async def daftar_petugas(sesi: dict[str, Any] = Depends(koordinator)) -> dict[str, Any]:
    return envelope({"hasil": [_akun_keluar(a) for a in db.daftar_akun(sesi["instansi_id"])]})


@router.post("/petugas")
async def tambah_petugas(
    body: PetugasBaruIn, request: Request, sesi: dict[str, Any] = Depends(koordinator)
) -> dict[str, Any]:
    sementara = admin_auth.buat_sandi_sementara()
    try:
        akun_id = db.buat_akun(
            sesi["instansi_id"], body.username, body.nama.strip(), body.peran, admin_auth.buat_hash(sementara)
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Nama pengguna itu sudah dipakai. Pilih yang lain.") from None
    db.catat_audit(
        "tambah_petugas", sesi["petugas"], sasaran=f"akun:{akun_id}",
        detail={"nama": body.nama.strip(), "username": body.username, "peran": body.peran},
        ip=ip_klien(request), instansi_id=sesi["instansi_id"],
    )
    # Kata sandi sementara hanya ditampilkan sekali ini; server hanya menyimpan hash-nya.
    return envelope({"id": akun_id, "username": body.username, "sandi_sementara": sementara})


class AktifIn(BaseModel):
    aktif: bool


@router.post("/petugas/{akun_id}/aktif")
async def ubah_aktif_petugas(
    akun_id: int, body: AktifIn, request: Request, sesi: dict[str, Any] = Depends(koordinator)
) -> dict[str, Any]:
    akun = _akun_instansi(akun_id, sesi)
    if akun_id == sesi["akun_id"]:
        raise HTTPException(422, "Anda tidak bisa menonaktifkan akun Anda sendiri.")
    db.set_akun_aktif(akun_id, body.aktif)
    db.catat_audit(
        "aktifkan_petugas" if body.aktif else "nonaktifkan_petugas", sesi["petugas"], sasaran=f"akun:{akun_id}",
        detail={"nama": akun["nama"], "username": akun["username"]},
        ip=ip_klien(request), instansi_id=sesi["instansi_id"],
    )
    return envelope({"id": akun_id, "aktif": body.aktif})


@router.post("/petugas/{akun_id}/reset-sandi")
async def reset_sandi_petugas(
    akun_id: int, request: Request, sesi: dict[str, Any] = Depends(koordinator)
) -> dict[str, Any]:
    akun = _akun_instansi(akun_id, sesi)
    sementara = admin_auth.buat_sandi_sementara()
    db.set_akun_sandi(akun_id, admin_auth.buat_hash(sementara), wajib_ganti=True)
    db.cabut_sesi_akun(akun_id)
    db.catat_audit(
        "reset_sandi_petugas", sesi["petugas"], sasaran=f"akun:{akun_id}",
        detail={"nama": akun["nama"], "username": akun["username"]},
        ip=ip_klien(request), instansi_id=sesi["instansi_id"],
    )
    return envelope({"id": akun_id, "username": akun["username"], "sandi_sementara": sementara})


# --------------------------------------------------------- tinjauan lembar
def tanggal_id(ts: float) -> str:
    waktu = dt.datetime.fromtimestamp(ts, tz=WIB)
    return f"{waktu.day} {BULAN[waktu.month - 1]} {waktu.year}"


def url_lembar(desa: dict[str, Any], lat: float | None, lon: float | None) -> str:
    param: dict[str, str] = {"nama": f"Desa {desa.get('nama') or ''}".strip(), "kabupaten": desa.get("kabupaten") or ""}
    if lat is not None and lon is not None:
        param = {"lat": str(lat), "lon": str(lon), **param}
    return f"{config.PUBLIC_BASE_URL}/#/app/lembar-desa?{urlencode(param)}"


class TinjauanIn(BaseModel):
    desa_kode: str = Field(..., min_length=4, max_length=20, pattern=r"^[0-9.]+$")
    catatan: str | None = Field(None, max_length=500)
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)


@router.post("/tinjauan")
async def setujui_lembar(
    body: TinjauanIn,
    request: Request,
    sesi: dict[str, Any] = Depends(petugas_masuk),
) -> dict[str, Any]:
    desa = db.get_desa(body.desa_kode)
    if not desa:
        raise HTTPException(404, "Kode desa tidak ditemukan di gazetir Lensa.")
    if not desa_di_wilayah(desa, sesi):
        raise HTTPException(403, f"Desa {desa['nama']} berada di luar wilayah {sesi['instansi']} ({sesi['kabupaten']}).")
    lat = desa.get("lat") if desa.get("lat") is not None else body.lat
    lon = desa.get("lon") if desa.get("lon") is not None else body.lon
    if lat is None or lon is None:
        raise HTTPException(
            422,
            "Desa ini belum punya titik acuan. Isi lintang dan bujur titik yang lembarnya Anda tinjau.",
        )
    catatan = (body.catatan or "").strip() or None
    tinjauan = db.simpan_tinjauan(desa, lat, lon, catatan, sesi["petugas"], instansi_id=sesi["instansi_id"])

    kabupaten = (desa.get("kabupaten") or "").removeprefix("Kabupaten ")
    isi = (
        f"Lembar Desa {desa.get('nama')} telah ditinjau BPBD {kabupaten}, "
        f"{tanggal_id(tinjauan['disetujui_at'])}. Buka untuk membaca."
    )
    notifikasi = db.simpan_notifikasi(
        tinjauan["id"], desa["kode"], "Lembar Desa ditinjau BPBD", isi, url_lembar(desa, lat, lon)
    )
    hasil_push = await push.kirim_untuk_desa(desa["kode"], notifikasi)
    db.catat_audit(
        "setujui_lembar",
        sesi["petugas"],
        sasaran=desa["kode"],
        detail={
            "desa": desa.get("nama"),
            "kabupaten": desa.get("kabupaten"),
            "catatan": catatan,
            "push": hasil_push,
        },
        ip=ip_klien(request),
        instansi_id=sesi["instansi_id"],
    )
    return envelope({"tinjauan": _tinjauan_keluar(tinjauan), "notifikasi": notifikasi, "push": hasil_push})


def _tinjauan_keluar(row: dict[str, Any]) -> dict[str, Any]:
    return {**row, "disetujui": iso(row["disetujui_at"])}


@router.get("/tinjauan")
async def daftar_tinjauan(
    limit: int = Query(50, ge=1, le=200),
    sesi: dict[str, Any] = Depends(petugas_masuk),
) -> dict[str, Any]:
    return envelope(
        {
            "hasil": [_tinjauan_keluar(r) for r in db.daftar_tinjauan(limit, sesi["instansi_id"])],
            "jumlah_langganan_push": db.hitung_langganan(),
        }
    )


@router.get("/audit")
async def log_audit(
    limit: int = Query(100, ge=1, le=500),
    sesi: dict[str, Any] = Depends(petugas_masuk),
) -> dict[str, Any]:
    rows = db.daftar_audit(limit, sesi["instansi_id"])
    return envelope({"hasil": [{**r, "waktu_iso": iso(r["waktu"])} for r in rows]})


# ------------------------------------------------------------ draf otomatis
def url_laporan(draf_id: int) -> str:
    return f"{config.PUBLIC_BASE_URL}/#/app/laporan-bpbd/{draf_id}"


@router.get("/draf")
async def daftar_draf(
    status: str = Query("menunggu", pattern="^(menunggu|dikirim|ditolak|semua)$"),
    sesi: dict[str, Any] = Depends(petugas_masuk),
) -> dict[str, Any]:
    rows = [r for r in db.daftar_draf(None if status == "semua" else status, 200) if draf_terlihat(r, sesi)]
    return envelope(
        {"hasil": [{**r, "dibuat": iso(r["dibuat_at"]), "ditinjau": iso(r["ditinjau_at"])} for r in rows]},
        derived=True,
        extra_meta={"label_turunan": "Draf disusun Lensa dari data PVMBG. Kutipan PVMBG tidak diubah."},
    )


@router.post("/draf/periksa")
async def periksa_sekarang(request: Request, sesi: dict[str, Any] = Depends(petugas_masuk)) -> dict[str, Any]:
    import asyncio

    from ..services import deteksi
    from ..status import status_payload

    try:
        terverifikasi = bool((await status_payload()).get("terverifikasi"))
    except Exception:  # noqa: BLE001 - tanpa status terverifikasi, hanya cek rekomendasi
        terverifikasi = False
    hasil = await asyncio.to_thread(deteksi.periksa, terverifikasi=terverifikasi)
    db.catat_audit("periksa_perubahan", sesi["petugas"], detail=hasil, ip=ip_klien(request), instansi_id=sesi["instansi_id"])
    return envelope(hasil)


class SetujuiDrafIn(BaseModel):
    catatan_bpbd: str = Field(..., min_length=10, max_length=1500)
    desa: list[str] = Field(..., min_length=1, max_length=300)


def _isi_notifikasi(draf: dict[str, Any], instansi: str, catatan: str) -> str:
    tanggal = draf.get("tanggal_sumber") or ""
    try:
        t = dt.date.fromisoformat(tanggal[:10])
        tanggal = f"{t.day} {BULAN[t.month - 1]} {t.year}"
    except ValueError:
        pass
    awal = f"{draf['judul']}{f' ({tanggal})' if tanggal else ''}."
    potong = catatan if len(catatan) <= 140 else catatan[:137].rstrip() + "…"
    return f"{awal} {instansi}: {potong} Buka untuk membaca."


def _draf_milik(draf_id: int, sesi: dict[str, Any]) -> dict[str, Any]:
    draf = db.ambil_draf(draf_id)
    # Draf di luar wilayah instansi dijawab "tidak ditemukan", sama seperti draf yang tidak ada.
    if not draf or not draf_terlihat(draf, sesi):
        raise HTTPException(404, "Draf tidak ditemukan.")
    return draf


@router.post("/draf/{draf_id}/setujui")
async def setujui_draf(
    draf_id: int,
    body: SetujuiDrafIn,
    request: Request,
    sesi: dict[str, Any] = Depends(petugas_masuk),
) -> dict[str, Any]:
    draf = _draf_milik(draf_id, sesi)
    if draf["status"] != "menunggu":
        raise HTTPException(409, "Draf ini sudah ditinjau.")
    kode_list = list(dict.fromkeys(k.strip() for k in body.desa if k.strip()))
    desa_list = [d for d in (db.get_desa(k) for k in kode_list) if d]
    if len(desa_list) != len(kode_list):
        raise HTTPException(422, "Ada kode desa yang tidak dikenal.")
    luar = [d["nama"] for d in desa_list if not desa_di_wilayah(d, sesi)]
    if luar:
        contoh = ", ".join(luar[:3]) + (f", dan {len(luar) - 3} lainnya" if len(luar) > 3 else "")
        raise HTTPException(403, f"Desa di luar wilayah {sesi['instansi']} ({sesi['kabupaten']}): {contoh}. Hapus dari pilihan.")
    instansi, catatan = sesi["instansi"], body.catatan_bpbd.strip()
    desa_dikirim = [{"kode": d["kode"], "nama": d["nama"], "kabupaten": d.get("kabupaten")} for d in desa_list]
    if not db.tutup_draf(
        draf_id, "dikirim", sesi["petugas"], instansi=instansi, catatan=catatan,
        desa_dikirim=desa_dikirim, instansi_id=sesi["instansi_id"],
    ):
        raise HTTPException(409, "Draf ini baru saja ditinjau petugas lain.")

    isi = _isi_notifikasi(draf, instansi, catatan)
    judul = f"Pembaruan dari {instansi}"
    url = url_laporan(draf_id)
    for d in desa_list:
        db.notifikasi_laporan(d["kode"], judul, isi, url)
    hasil_push = await push.kirim_ke_banyak_desa(
        {d["kode"]: {"judul": judul, "isi": isi, "url": url, "tag": f"lensa-laporan-{draf_id}"} for d in desa_list}
    )
    db.catat_audit(
        "setujui_draf",
        sesi["petugas"],
        sasaran=f"draf:{draf_id}",
        detail={"judul": draf["judul"], "instansi": instansi, "jumlah_desa": len(desa_list), "push": hasil_push},
        ip=ip_klien(request),
        instansi_id=sesi["instansi_id"],
    )
    return envelope({"id": draf_id, "isi": isi, "url": url, "jumlah_desa": len(desa_list), "push": hasil_push})


class TolakDrafIn(BaseModel):
    alasan: str = Field(..., min_length=3, max_length=500)


@router.post("/draf/{draf_id}/tolak")
async def tolak_draf(
    draf_id: int,
    body: TolakDrafIn,
    request: Request,
    sesi: dict[str, Any] = Depends(petugas_masuk),
) -> dict[str, Any]:
    _draf_milik(draf_id, sesi)
    if not db.tutup_draf(draf_id, "ditolak", sesi["petugas"], alasan_tolak=body.alasan.strip(), instansi_id=sesi["instansi_id"]):
        raise HTTPException(409, "Draf sudah ditinjau.")
    db.catat_audit(
        "tolak_draf", sesi["petugas"], sasaran=f"draf:{draf_id}", detail={"alasan": body.alasan.strip()},
        ip=ip_klien(request), instansi_id=sesi["instansi_id"],
    )
    return envelope({"id": draf_id, "status": "ditolak"})
