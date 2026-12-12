from __future__ import annotations

import json

from fastapi import APIRouter, Path, Query

from ..db import connect
from ..errors import error_response
from ..schemas import Envelope
from ..services.common import age_seconds, json_loads_maybe

router = APIRouter(tags=["ground-movement"])


@router.get("/ground-movements")
def list_ground_movements(
    city_id: str | None = Query(None),
    from_date: str | None = Query(None, alias="from"),
    to_date: str | None = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    con = connect()
    try:
        where = []
        args = []
        if city_id:
            where.append("city_id = ?")
            args.append(city_id)
        if from_date:
            where.append("substr(tanggal,1,10) >= ?")
            args.append(from_date)
        if to_date:
            where.append("substr(tanggal,1,10) <= ?")
            args.append(to_date)
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        total = con.execute(f"SELECT COUNT(*) FROM ground_movement {where_sql}", args).fetchone()[0]
        rows = con.execute(
            f"""SELECT id, judul, provinsi, kabupaten_kota, kecamatan, tanggal, source_url, fetched_at
                FROM ground_movement {where_sql}
                ORDER BY tanggal DESC, id DESC LIMIT ? OFFSET ?""",
            [*args, limit, (page - 1) * limit],
        ).fetchall()
        items = [dict(r) for r in rows]
        latest = items[0] if items else None
        return Envelope(
            data={"items": [{k:v for k,v in i.items() if k not in ('source_url','fetched_at')} for i in items], "page": page, "limit": limit, "total": int(total)},
            sumber={"url": latest["source_url"], "diambil_pada": latest["fetched_at"], "umur_detik": age_seconds(latest["fetched_at"])} if latest else None,
            stale=len(items) == 0,
            catatan_lensa=None if items else "Data gerakan tanah belum tersedia.",
        ).model_dump()
    finally:
        con.close()


@router.get("/ground-movements/{gm_id}")
def detail_ground_movement(gm_id: str = Path(..., min_length=1)):
    con = connect()
    try:
        row = con.execute("SELECT * FROM ground_movement WHERE id=?", (gm_id,)).fetchone()
        if not row:
            return error_response(404, "tidak_ditemukan", "Kajian gerakan tanah tidak ditemukan.")
        d = dict(row)
        recs = con.execute("SELECT urutan, teks_html FROM ground_movement_rekomendasi WHERE gm_id=? ORDER BY urutan", (gm_id,)).fetchall()
        raw = json_loads_maybe(d.get("raw_json"), {})
        share_url = None
        if isinstance(raw, dict):
            share_url = ((raw.get("share") or {}).get("url"))
        return Envelope(
            data={
                "id": d["id"],
                "judul": d["judul"],
                "provinsi": d["provinsi"],
                "kabupaten_kota": d["kabupaten_kota"],
                "kecamatan": d["kecamatan"],
                "kelurahan": d["kelurahan"],
                "tanggal": d["tanggal"],
                "kutipan": {
                    "deskripsi": d["deskripsi"],
                    "kerentanan": d["kerentanan"],
                    "rekomendasi_ringkas": d["rekomendasi_ringkas"],
                },
                "rekomendasi": [r["teks_html"] for r in recs],
                "share_url": share_url,
            },
            sumber={"url": d["source_url"], "diambil_pada": d["fetched_at"], "umur_detik": age_seconds(d["fetched_at"])},
            stale=False,
            catatan_lensa=None,
        ).model_dump()
    finally:
        con.close()


@router.get("/kabupaten/{city_id}/kajian")
def kajian_kabupaten(city_id: str):
    con = connect()
    try:
        volcano_codes = [r["volcano_code"] for r in con.execute("SELECT volcano_code FROM region_map WHERE city_id=?", (city_id,)).fetchall()]
        reports = []
        for code in volcano_codes:
            row = con.execute(
                """SELECT noticenumber, code, tanggal, rekomendasi, source_url, fetched_at
                   FROM var_report WHERE code=? ORDER BY tanggal DESC, noticenumber DESC LIMIT 1""",
                (code,),
            ).fetchone()
            if row:
                reports.append({
                    "code": row["code"],
                    "noticenumber": row["noticenumber"],
                    "tanggal": row["tanggal"],
                    "kutipan_rekomendasi": row["rekomendasi"],
                    "sumber": {"url": row["source_url"], "diambil_pada": row["fetched_at"], "umur_detik": age_seconds(row["fetched_at"])},
                })
        gms = con.execute(
            """SELECT id, judul, tanggal, source_url, fetched_at FROM ground_movement
               WHERE city_id=? ORDER BY tanggal DESC LIMIT 50""",
            (city_id,),
        ).fetchall()
        items = [dict(r) for r in gms]
        latest = items[0] if items else (reports[0]["sumber"] if reports else None)
        return Envelope(
            data={
                "city_id": city_id,
                "gunung_api": volcano_codes,
                "rekomendasi_gunung_api_terkini": reports,
                "kajian_gerakan_tanah": [{k:v for k,v in i.items() if k not in ('source_url','fetched_at')} for i in items],
            },
            sumber={"url": latest["source_url"], "diambil_pada": latest["fetched_at"], "umur_detik": age_seconds(latest["fetched_at"])} if items else (latest if isinstance(latest, dict) else None),
            stale=len(items) == 0 and len(reports) == 0,
            catatan_lensa="Pemetaan gunung_api->kabupaten memakai region_map manual; verifikasi diperlukan." if volcano_codes else None,
        ).model_dump()
    finally:
        con.close()
