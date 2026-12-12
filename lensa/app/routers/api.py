from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, Query
from fastapi.responses import PlainTextResponse

from gunungapi.rekomendasi_versi import versi_unik
from lensa.cek_titik import cek_titik as cek_titik_lensa
from lensa.magma_client import MagmaClient, MagmaConfig

from ..config import get_settings
from ..db import connect
from ..errors import error_response
from ..services.common import age_seconds, json_loads_maybe, meta, now_iso, parse_iso
from ..services.conformity import record_conformity
from ..services.status import get_official_status

router = APIRouter(prefix="/api", tags=["lensa-api"])
UTC = timezone.utc
ROOT = Path(__file__).resolve().parents[3]
REGION_MAP_PATH = Path(__file__).resolve().parents[1] / "data" / "region_map.json"


def _row_to_dict(row) -> dict[str, Any]:
    return dict(row) if row is not None else {}


def _snapshot_mode_active(con) -> tuple[bool, str | None]:
    # Mode beku sederhana: aktif jika belum ada snapshot status segar dan tidak ada kredensial aktif? 
    # Kita aktifkan banner bila semua job belum pernah sukses.
    row = con.execute("SELECT 1 FROM ingest_run WHERE status='ok' LIMIT 1").fetchone()
    if row:
        return False, None
    # gunakan waktu DB terbaru jika ada
    row2 = con.execute("SELECT MAX(fetched_at) AS t FROM volcano_status_snapshot").fetchone()
    t = row2["t"] if row2 else None
    return True, t


def _status_payload(code: str, con) -> dict[str, Any]:
    # gunakan snapshot terbaru + conformity log bila ada
    row = con.execute(
        """SELECT code, level, nama_level, tanggal, source_url, fetched_at
           FROM volcano_status_snapshot WHERE code=? AND is_current=1
           ORDER BY fetched_at DESC, id DESC LIMIT 1""",
        (code,),
    ).fetchone()
    if not row:
        return {
            "code": code,
            "status": "unavailable",
            "level": None,
            "nama_level": None,
            "tanggal": None,
            "sumber": None,
            "diambil": None,
            "kedaluwarsa": True,
            "turunan": False,
            "catatan": "Data status belum tersedia.",
        }
    st = get_official_status(code)
    sumber = (st.get("sumber") or {}).get("url")
    fetched = (st.get("sumber") or {}).get("diambil_pada")
    stale = bool(st.get("stale"))
    unavailable = st["data"]["status"] == "unavailable"
    return {
        "code": code,
        "status": "unavailable" if unavailable else "available",
        "level": st["data"].get("level"),
        "nama_level": st["data"].get("nama_level"),
        "tanggal": st["data"].get("tanggal"),
        "waktu_berlaku": st["data"].get("tanggal"),
        "sumber": sumber,
        "diterbitkan": st["data"].get("tanggal"),
        "diambil": fetched,
        "kedaluwarsa": stale,
        "turunan": False,
        "catatan": st.get("catatan_lensa"),
    }


@router.get("/status")
def status_all():
    con = connect()
    try:
        codes = [r["code"] for r in con.execute("SELECT code FROM volcano ORDER BY nama").fetchall()]
        items = [_status_payload(code, con) for code in codes]
        frozen, frozen_at = _snapshot_mode_active(con)
        return {
            "items": items,
            "mode_beku": frozen,
            "mode_beku_label": f"Data per {frozen_at}; akses API kompetisi telah berakhir" if frozen else None,
            "catatan": "Aplikasi ini bukan kanal peringatan resmi PVMBG.",
        }
    finally:
        con.close()


@router.get("/status/{code}")
def status_one(code: str):
    con = connect()
    try:
        row = con.execute("SELECT 1 FROM volcano WHERE code=? LIMIT 1", (code,)).fetchone()
        payload = _status_payload(code, con)
        if not row and payload["status"] == "unavailable" and payload["sumber"] is None:
            return error_response(404, "tidak_ditemukan", "Kode gunung api tidak ditemukan.")
        frozen, frozen_at = _snapshot_mode_active(con)
        payload["mode_beku"] = frozen
        payload["mode_beku_label"] = f"Data per {frozen_at}; akses API kompetisi telah berakhir" if frozen else None
        return payload
    finally:
        con.close()


@router.get("/rekomendasi/{code}")
def rekomendasi(code: str):
    con = connect()
    try:
        rows = con.execute(
            """SELECT noticenumber, tanggal, rekomendasi, source_url, fetched_at, raw_json
               FROM var_report WHERE code=? ORDER BY tanggal ASC, noticenumber ASC""",
            (code,),
        ).fetchall()
        if not rows:
            exists = con.execute("SELECT 1 FROM volcano WHERE code=? LIMIT 1", (code,)).fetchone()
            if not exists:
                return error_response(404, "tidak_ditemukan", "Kode gunung api tidak ditemukan.")
            return error_response(503, "data_belum_tersedia", "Data laporan belum tersedia.")
        items = []
        for r in rows:
            raw = json_loads_maybe(r["raw_json"], {})
            items.append({
                "gunung_api": {"code": code},
                "laporan_terakhir": {
                    "noticenumber": r["noticenumber"],
                    "tanggal": r["tanggal"],
                    "rekomendasi": r["rekomendasi"],
                },
                "_fetched_at": r["fetched_at"],
                "share": raw.get("share") if isinstance(raw, dict) else None,
            })
        # gunakan builder existing dari modul gunungapi
        versi = bangun_versi(code, con) if False else []  # builder ini baca dari raw_response; fallback manual
        # fallback manual dari var_report
        from gunungapi.rekomendasi_versi import normalisasi, diff_kata, perubahan_entitas, entitas
        import hashlib
        versi = []
        first_hash = {}
        for it in items:
            lap = it["laporan_terakhir"]
            teks = lap.get("rekomendasi") or ""
            if not teks.strip():
                continue
            h = hashlib.sha256(normalisasi(teks).encode()).hexdigest()[:16]
            if versi and versi[-1]["hash"] == h:
                v = versi[-1]
                v["terakhir_noticenumber"] = lap["noticenumber"]
                v["terakhir_tanggal"] = lap["tanggal"]
                v["jumlah_laporan"] += 1
                continue
            prev = versi[-1] if versi else None
            v = {
                "code": code,
                "versi_ke": len(versi) + 1,
                "hash": h,
                "sama_dengan_versi": first_hash.get(h),
                "teks_verbatim": teks,
                "mulai_noticenumber": lap["noticenumber"],
                "mulai_tanggal": lap["tanggal"],
                "terakhir_noticenumber": lap["noticenumber"],
                "terakhir_tanggal": lap["tanggal"],
                "jumlah_laporan": 1,
                "share_url": ((it.get("share") or {}).get("url")),
                "fetched_at": it["_fetched_at"],
                "diff_dari_sebelumnya": diff_kata(prev["teks_verbatim"], teks) if prev else None,
                "perubahan_entitas": perubahan_entitas(prev["teks_verbatim"], teks) if prev else None,
                "entitas": entitas(teks),
            }
            first_hash.setdefault(h, v["versi_ke"])
            versi.append(v)
        unik = versi_unik(versi)
        latest = unik[-1] if unik else None
        return {
            "code": code,
            "jumlah_versi": len(unik),
            "versi_unik": unik,
            "terkini": latest,
            "sumber": rows[-1]["source_url"] if rows else None,
            "diterbitkan": latest["terakhir_tanggal"] if latest else None,
            "diambil": rows[-1]["fetched_at"] if rows else None,
            "kedaluwarsa": False,
            "turunan": True,
            "catatan": "Informasi turunan Lensa, bukan informasi resmi PVMBG.",
        }
    finally:
        con.close()


@router.get("/rekomendasi/{code}/terkini.json")
def rekomendasi_terkini(code: str):
    data = rekomendasi(code)
    if isinstance(data, dict) and "terkini" in data:
        data["disclaimer"] = "Aplikasi ini bukan kanal peringatan resmi PVMBG."
    return data


@router.get("/kajian-sekitar")
def kajian_sekitar(lat: float = Query(...), lon: float = Query(...), radius_km: float = Query(10, gt=0, le=100)):
    con = connect()
    try:
        has = con.execute("SELECT name FROM sqlite_master WHERE name='kajian'").fetchone()
        if has:
            from gerakantanah.lokasi import kajian_sekitar as _kajian
            res = _kajian(lat, lon, radius_km=radius_km, con=con)
        else:
            # fallback dari tabel ground_movement (minimal)
            rows = con.execute("""SELECT id, judul, tanggal, kabupaten_kota, kecamatan, latitude, longitude, source_url, fetched_at
                               FROM ground_movement WHERE latitude IS NOT NULL AND longitude IS NOT NULL""").fetchall()
            if rows is None:
                rows = []
            # jika schema kita tidak punya kolom latitude/longitude, kembalikan kosong dengan catatan
            res = {"lat": lat, "lon": lon, "radius_km": radius_km, "jumlah": 0, "hasil": [],
                   "catatan": "Data kajian belum dinormalisasi ke tabel kajian. Jalankan ingest gerakan tanah."}
        res["sumber"] = "MAGMA Indonesia, PVMBG"
        res["diambil"] = now_iso()
        res["kedaluwarsa"] = False
        res["turunan"] = True
        return res
    finally:
        con.close()


class _GWAdapter:
    """Adapter MagmaClient -> interface cek_titik (gw.get(path, params, auth, max_age_s))."""
    def __init__(self, client: MagmaClient):
        self.client = client
    def get(self, path, params=None, *, auth=False, max_age_s=None):
        r = self.client.get(path, params=params, auth=auth, use_cache=True, max_age_s=max_age_s)
        return r["status_code"], r["body"]


def _do_cek_titik(lat, lon):
    client = MagmaClient(MagmaConfig.from_env(db_path=get_settings().db_path))
    try:
        res = cek_titik_lensa(_GWAdapter(client), lat, lon)
    finally:
        client.close()
    res["sumber"] = "MAGMA Indonesia, PVMBG"
    res["diambil"] = res.pop("diperiksa_at", now_iso())
    res["diterbitkan"] = None
    res["kedaluwarsa"] = False
    res["turunan"] = True
    res["disclaimer"] = "Aplikasi ini bukan kanal peringatan resmi PVMBG."
    return res


@router.post("/cek-titik")
def cek_titik(payload: dict = Body(...)):
    lat = payload.get("lat")
    lon = payload.get("lon")
    if lat is None or lon is None:
        return error_response(400, "parameter_tidak_valid", "lat dan lon wajib diisi.")
    try:
        return _do_cek_titik(lat, lon)
    except Exception as e:
        return error_response(400, "parameter_tidak_valid", str(e))


@router.get("/cek-titik")
def cek_titik_get(lat: float = Query(...), lon: float = Query(...)):
    try:
        return _do_cek_titik(lat, lon)
    except Exception as e:
        return error_response(400, "parameter_tidak_valid", str(e))


def _do_zona_resmi(lat, lon):
    from gerakantanah.lokasi import zona_resmi as _zona
    client = MagmaClient(MagmaConfig.from_env(db_path=get_settings().db_path))
    try:
        fetcher = lambda path, params: (lambda r: (r["status_code"], r["body"]))(client.get(path, params, auth=False, max_age_s=24*3600))
        res = _zona(lat, lon, fetcher=fetcher)
    finally:
        client.close()
    res["sumber"] = "MAGMA Indonesia, PVMBG"
    res["diterbitkan"] = None
    res["kedaluwarsa"] = False
    return res


@router.post("/zona-resmi")
def zona_resmi(payload: dict = Body(...)):
    lat = payload.get("lat")
    lon = payload.get("lon")
    if lat is None or lon is None:
        return error_response(400, "parameter_tidak_valid", "lat dan lon wajib diisi.")
    try:
        return _do_zona_resmi(lat, lon)
    except Exception as e:
        return error_response(400, "parameter_tidak_valid", str(e))


@router.get("/zona-resmi")
def zona_resmi_get(lat: float = Query(...), lon: float = Query(...)):
    try:
        return _do_zona_resmi(lat, lon)
    except Exception as e:
        return error_response(400, "parameter_tidak_valid", str(e))


@router.get("/desa")
def cari_desa(q: str = Query("", min_length=0)):
    con = connect()
    try:
        if not q:
            return {"items": [], "sumber": "internal://region", "diambil": None, "kedaluwarsa": False}
        rows = con.execute(
            """SELECT jenis, id, nama, parent_id FROM region
               WHERE nama LIKE ? ORDER BY jenis, nama LIMIT 50""",
            (f"%{q.upper()}%",),
        ).fetchall()
        return {"items": [dict(r) for r in rows], "sumber": "MAGMA/kemendagri (sesuai ingest)", "diambil": None, "kedaluwarsa": False}
    finally:
        con.close()


@router.get("/kasus-mirip/{gm_id}")
def kasus_mirip(gm_id: str):
    # placeholder aman: kembalikan kosong bila model belum dibangun
    return {
        "id": gm_id,
        "items": [],
        "sumber": "MAGMA Indonesia, PVMBG",
        "diambil": None,
        "kedaluwarsa": False,
        "turunan": True,
        "catatan": "Kasus mirip belum dihitung pada snapshot ini.",
    }


@router.get("/feed/perubahan-rekomendasi.atom", response_class=PlainTextResponse)
@router.get("/rekomendasi-feed/perubahan.atom", response_class=PlainTextResponse)
def feed_atom():
    # feed sederhana dari var_report terbaru; aman walau kosong
    con = connect()
    try:
        rows = con.execute(
            """SELECT code, noticenumber, tanggal, rekomendasi, fetched_at, source_url
               FROM var_report ORDER BY tanggal DESC, noticenumber DESC LIMIT 30"""
        ).fetchall()
        items = []
        for r in rows:
            title = f"Rekomendasi {r['code']} {r['tanggal'] or ''}".strip()
            link = f"/api/rekomendasi/{r['code']}/terkini.json"
            items.append(f"""  <entry>
    <title>{title}</title>
    <id>urn:lensa:var:{r['noticenumber']}</id>
    <updated>{r['fetched_at'] or ''}</updated>
    <link href="{link}" />
    <summary>Perubahan rekomendasi dari laporan {r['noticenumber']}. Sumber: MAGMA Indonesia, PVMBG.</summary>
  </entry>""")
        updated = rows[0]["fetched_at"] if rows else now_iso()
        return f"""<?xml version=\"1.0\" encoding=\"utf-8\"?>
<feed xmlns=\"http://www.w3.org/2005/Atom\">
  <title>Lensa MAGMA - Perubahan Rekomendasi</title>
  <id>urn:lensa:feed:perubahan-rekomendasi</id>
  <updated>{updated}</updated>
  <subtitle>Catatan perubahan dokumen rekomendasi PVMBG. Bukan kanal peringatan resmi PVMBG.</subtitle>
{chr(10).join(items)}
</feed>"""
    finally:
        con.close()
