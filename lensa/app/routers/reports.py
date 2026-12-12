from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Path, Query

from ..db import connect
from ..errors import error_response
from ..schemas import Envelope
from ..services.recommendations import categorize_recommendation
from ..services.status import _parse_iso

router = APIRouter(tags=["reports"])


def _validate_date(value: str | None, name: str):
    if value is None:
        return None
    try:
        dt = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return error_response(400, "parameter_tidak_valid", f"Parameter {name} harus format YYYY-MM-DD.")
    if dt.isoformat() < "2015-05-01":
        return error_response(400, "parameter_tidak_valid", "Parameter tanggal tidak boleh sebelum 2015-05-01.")
    return dt.isoformat()


@router.get("/volcanoes/{code}/reports")
def list_reports(
    code: str = Path(..., min_length=2, max_length=20),
    from_date: str | None = Query(None, alias="from"),
    to_date: str | None = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    fd = _validate_date(from_date, "from")
    if hasattr(fd, "status_code"):
        return fd
    td = _validate_date(to_date, "to")
    if hasattr(td, "status_code"):
        return td
    if fd and td and fd > td:
        return error_response(400, "parameter_tidak_valid", "Parameter from tidak boleh lebih besar dari to.")

    con = connect()
    try:
        exists = con.execute("SELECT 1 FROM volcano WHERE code=? LIMIT 1", (code,)).fetchone()
        if not exists:
            # kalau ada report tapi volcano stub belum ada, tetap boleh; cek reports
            has_report = con.execute("SELECT 1 FROM var_report WHERE code=? LIMIT 1", (code,)).fetchone()
            if not has_report:
                return error_response(404, "tidak_ditemukan", "Kode gunung api tidak ditemukan.")

        where = ["code=?"]
        args: list = [code]
        if fd:
            where.append("tanggal >= ?")
            args.append(fd)
        if td:
            where.append("tanggal <= ?")
            args.append(td)
        where_sql = " AND ".join(where)
        total = con.execute(f"SELECT COUNT(*) FROM var_report WHERE {where_sql}", args).fetchone()[0]
        offset = (page - 1) * limit
        rows = con.execute(
            f"""
            SELECT noticenumber, code, tanggal, periode, jenis_laporan, status_level, source_url, fetched_at
            FROM var_report WHERE {where_sql}
            ORDER BY tanggal DESC, noticenumber DESC
            LIMIT ? OFFSET ?
            """,
            [*args, limit, offset],
        ).fetchall()
        items = [dict(r) for r in rows]
        latest = items[0] if items else None
        umur = None
        if latest and latest.get("fetched_at"):
            dt = _parse_iso(latest["fetched_at"])
            if dt:
                umur = int((datetime.now(dt.tzinfo) - dt).total_seconds())
        return Envelope(
            data={"items": [{k: v for k, v in it.items() if k not in ("source_url", "fetched_at")} for it in items], "page": page, "limit": limit, "total": int(total)},
            sumber={"url": latest["source_url"], "diambil_pada": latest["fetched_at"], "umur_detik": umur} if latest else None,
            stale=len(items) == 0,
            catatan_lensa=None if items else "Arsip laporan belum tersedia untuk filter ini.",
        ).model_dump()
    finally:
        con.close()


@router.get("/reports/{noticenumber}")
def report_detail(noticenumber: str = Path(..., min_length=3, max_length=64)):
    con = connect()
    try:
        row = con.execute(
            """
            SELECT noticenumber, code, tanggal, periode, jenis_laporan, dibuat_oleh,
                   visual_json, klimatologi_json, gempa_json, rekomendasi, status_level,
                   source_url, fetched_at, raw_json
            FROM var_report WHERE noticenumber=?
            """,
            (noticenumber,),
        ).fetchone()
        if not row:
            return error_response(404, "tidak_ditemukan", "Laporan tidak ditemukan.")
        d = dict(row)
        raw = json.loads(d["raw_json"])
        share_url = ((raw.get("share") or {}).get("url")) if isinstance(raw, dict) else None
        kutipan = {
            "visual": json.loads(d["visual_json"]) if d["visual_json"] else None,
            "klimatologi": json.loads(d["klimatologi_json"]) if d["klimatologi_json"] else None,
            "gempa": json.loads(d["gempa_json"]) if d["gempa_json"] else None,
            "rekomendasi": d["rekomendasi"],
        }
        umur = None
        dt = _parse_iso(d["fetched_at"])
        if dt:
            umur = int((datetime.now(dt.tzinfo) - dt).total_seconds())
        return Envelope(
            data={
                "noticenumber": d["noticenumber"],
                "code": d["code"],
                "tanggal": d["tanggal"],
                "periode": d["periode"],
                "jenis_laporan": d["jenis_laporan"],
                "dibuat_oleh": d["dibuat_oleh"],
                "status_level": d["status_level"],
                "kutipan": kutipan,
                "share_url": share_url,
            },
            sumber={"url": d["source_url"], "diambil_pada": d["fetched_at"], "umur_detik": umur},
            stale=False,
            catatan_lensa=None,
        ).model_dump()
    finally:
        con.close()


@router.get("/reports/{noticenumber}/quakes")
def report_quakes(noticenumber: str = Path(..., min_length=3, max_length=64)):
    con = connect()
    try:
        row = con.execute(
            "SELECT noticenumber, code, source_url, fetched_at, raw_json FROM var_report WHERE noticenumber=?",
            (noticenumber,),
        ).fetchone()
        if not row:
            return error_response(404, "tidak_ditemukan", "Laporan tidak ditemukan.")
        raw = json.loads(row["raw_json"])
        parsed = None
        try:
            from gunungapi.parse_var import parse_laporan
            parsed = parse_laporan(raw)
        except Exception:
            parsed = None
        quakes = (parsed or {}).get("gempa") if isinstance(parsed, dict) else []
        umur = None
        dt = _parse_iso(row["fetched_at"])
        if dt:
            umur = int((datetime.now(dt.tzinfo) - dt).total_seconds())
        return Envelope(
            data={"noticenumber": row["noticenumber"], "code": row["code"], "gempa": quakes or [], "parser": "gunungapi.parse_var"},
            sumber={"url": row["source_url"], "diambil_pada": row["fetched_at"], "umur_detik": umur},
            stale=False,
            catatan_lensa="Hasil parser bersifat turunan; teks asli tetap ada di endpoint detail laporan.",
        ).model_dump()
    finally:
        con.close()


@router.get("/reports/{noticenumber}/similar")
def report_similar(noticenumber: str = Path(..., min_length=3, max_length=64)):
    con = connect()
    try:
        row = con.execute("SELECT noticenumber, code, source_url, fetched_at FROM var_report WHERE noticenumber=?", (noticenumber,)).fetchone()
        if not row:
            return error_response(404, "tidak_ditemukan", "Laporan tidak ditemukan.")
        umur = None
        dt = _parse_iso(row["fetched_at"])
        if dt:
            umur = int((datetime.now(dt.tzinfo) - dt).total_seconds())
        return Envelope(
            data={"noticenumber": row["noticenumber"], "code": row["code"], "items": []},
            sumber={"url": row["source_url"], "diambil_pada": row["fetched_at"], "umur_detik": umur},
            stale=False,
            catatan_lensa="Kasus mirip belum dihitung pada snapshot ini.",
        ).model_dump()
    finally:
        con.close()


@router.get("/recommendations")
def recommendations(kategori: str | None = Query(None), code: str | None = Query(None), limit: int = Query(50, ge=1, le=200)):
    con = connect()
    try:
        where = ["rekomendasi IS NOT NULL", "trim(rekomendasi) != ''"]
        args = []
        if code:
            where.append("code=?")
            args.append(code)
        rows = con.execute(
            f"SELECT noticenumber, code, tanggal, rekomendasi, source_url, fetched_at FROM var_report WHERE {' AND '.join(where)} ORDER BY tanggal DESC, noticenumber DESC LIMIT ?",
            [*args, limit],
        ).fetchall()
        items = []
        for r in rows:
            cats = categorize_recommendation(r["rekomendasi"])
            if kategori and kategori not in {c['kategori'] for c in cats}:
                continue
            items.append({
                "noticenumber": r["noticenumber"],
                "code": r["code"],
                "tanggal": r["tanggal"],
                "kategori": cats,
                "kutipan_rekomendasi": r["rekomendasi"],
            })
        latest = rows[0] if rows else None
        umur = None
        if latest:
            dt = _parse_iso(latest["fetched_at"])
            if dt:
                umur = int((datetime.now(dt.tzinfo) - dt).total_seconds())
        return Envelope(
            data={"items": items[:limit], "kategori_filter": kategori},
            sumber={"url": latest["source_url"], "diambil_pada": latest["fetched_at"], "umur_detik": umur} if latest else None,
            stale=len(items) == 0,
            catatan_lensa="Kategori adalah turunan aturan kata kunci Lensa, bukan klasifikasi resmi PVMBG.",
        ).model_dump()
    finally:
        con.close()
