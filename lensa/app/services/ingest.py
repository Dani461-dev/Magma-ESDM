from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from lensa.magma_client import MagmaClient, MagmaConfig

from ..config import get_settings
from ..db import connect
from .common import now_iso

UTC = timezone.utc


def _iso_now() -> str:
    return now_iso()


def _begin_run(con, job: str, kursor: dict | None = None) -> int:
    cur = con.execute(
        "INSERT INTO ingest_run(job, mulai, status, jumlah, kursor_json) VALUES (?,?,?,?,?)",
        (job, _iso_now(), "running", 0, json.dumps(kursor, ensure_ascii=False) if kursor else None),
    )
    con.commit()
    return int(cur.lastrowid)


def _finish_run(con, run_id: int, status: str, jumlah: int, error: str | None = None, kursor: dict | None = None) -> None:
    con.execute(
        "UPDATE ingest_run SET selesai=?, status=?, jumlah=?, error=?, kursor_json=? WHERE id=?",
        (_iso_now(), status, jumlah, (error or None), json.dumps(kursor, ensure_ascii=False) if kursor else None, run_id),
    )
    con.commit()


def _extract_list(body: Any, *keys: str) -> list[dict[str, Any]]:
    if isinstance(body, list):
        return [x for x in body if isinstance(x, dict)]
    if isinstance(body, dict):
        for key in keys:
            v = body.get(key)
            if isinstance(v, list):
                return [x for x in v if isinstance(x, dict)]
        data = body.get("data")
        if isinstance(data, dict):
            for key in keys:
                v = data.get(key)
                if isinstance(v, list):
                    return [x for x in v if isinstance(x, dict)]
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
    return []


def _pick(d: dict[str, Any], *keys: str, default=None):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def _upsert_volcano(con, item: dict[str, Any]) -> None:
    # Bentuk endpoint bisa bervariasi; ambil field yang umum.
    code = _pick(item, "ga_code", "code", "volcano_code")
    nama = _pick(item, "ga_nama_gapi", "nama", "name", "volcano_name")
    if not code or not nama:
        return
    con.execute(
        """
        INSERT INTO volcano(code, nama, lat, lon, elevation_m, smithsonian_id, province, district, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(code) DO UPDATE SET
          nama=excluded.nama,
          lat=COALESCE(excluded.lat, volcano.lat),
          lon=COALESCE(excluded.lon, volcano.lon),
          elevation_m=COALESCE(excluded.elevation_m, volcano.elevation_m),
          smithsonian_id=COALESCE(excluded.smithsonian_id, volcano.smithsonian_id),
          province=COALESCE(excluded.province, volcano.province),
          district=COALESCE(excluded.district, volcano.district),
          updated_at=excluded.updated_at
        """,
        (
            str(code),
            str(nama),
            _pick(item, "ga_lat_gapi", "latitude", "lat"),
            _pick(item, "ga_lon_gapi", "longitude", "lon", "lng"),
            _pick(item, "ga_elev_gapi", "elevation", "elevation_m"),
            _pick(item, "smithsonian_id", "ga_smithsonian_id"),
            _pick(item, "ga_prov_gapi", "province"),
            _pick(item, "ga_kab_gapi", "district", "kabupaten"),
            _iso_now(),
        ),
    )


def _extract_level_name(item: dict[str, Any]) -> str | None:
    for k in ("status", "nama_level", "level_text", "ga_status_text", "ga_status"):
        v = item.get(k)
        if isinstance(v, str) and v.strip() and not v.strip().isdigit():
            return v.strip()
    period = item.get("period")
    if isinstance(period, dict):
        for k in ("status", "text"):
            v = period.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
    return None


def _extract_level(item: dict[str, Any]) -> int | None:
    for k in ("ga_status", "level", "status_level", "activity_level"):
        v = item.get(k)
        if isinstance(v, int):
            return v
        if isinstance(v, str) and v.strip().isdigit():
            return int(v.strip())
    period = item.get("period")
    if isinstance(period, dict):
        v = period.get("level")
        if isinstance(v, int):
            return v
        if isinstance(v, str) and v.strip().isdigit():
            return int(v.strip())
    name = _extract_level_name(item)
    if name:
        import re
        m = re.search(r"Level\s+(I{1,4}|IV|V|[1-4])", name, re.I)
        if m:
            roman = m.group(1).upper()
            mapping = {"I": 1, "II": 2, "III": 3, "IV": 4, "1": 1, "2": 2, "3": 3, "4": 4}
            return mapping.get(roman)
    return None


def _flatten_status_items(body: Any) -> list[dict[str, Any]]:
    # Bentuk bisa list polos, atau objek dengan latest/data.
    if isinstance(body, list):
        return [x for x in body if isinstance(x, dict)]
    if not isinstance(body, dict):
        return []
    # status-date: {latest:[{level,status,daftar_gunungapi:[{name,date}]}]}
    if isinstance(body.get("latest"), list):
        out = []
        for group in body["latest"]:
            if not isinstance(group, dict):
                continue
            level = group.get("level")
            nama_level = group.get("status")
            for g in group.get("daftar_gunungapi", []) or []:
                if isinstance(g, dict):
                    out.append({
                        "name": g.get("name") or g.get("nama"),
                        "tanggal": g.get("date") or g.get("tanggal"),
                        "level": level,
                        "nama_level": nama_level,
                    })
        if out:
            return out
    for key in ("data", "results", "volcanoes", "items"):
        v = body.get(key)
        if isinstance(v, list):
            return [x for x in v if isinstance(x, dict)]
    if body:
        # mungkin single object map code->...
        return [body]
    return []


def ingest_volcano_list(db_path: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    con = connect(db_path or settings.db_path)
    run_id = _begin_run(con, "volcano_list")
    count = 0
    client = MagmaClient(MagmaConfig.from_env(db_path=db_path or settings.db_path))
    try:
        resp = client.get("/api/v2/volcano/list", max_age_s=3600)
        items = _extract_list(resp["body"], "data", "results", "volcanoes", "items")
        for item in items:
            _upsert_volcano(con, item)
            count += 1
        con.commit()
        _finish_run(con, run_id, "ok", count)
        return {"job": "volcano_list", "count": count}
    except Exception as e:
        _finish_run(con, run_id, "error", count, error=type(e).__name__)
        raise
    finally:
        client.close()
        con.close()


def ingest_volcano_status(db_path: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    con = connect(db_path or settings.db_path)
    run_id = _begin_run(con, "volcano_status")
    count = 0
    client = MagmaClient(MagmaConfig.from_env(db_path=db_path or settings.db_path))
    try:
        resp = client.get("/api/v2/volcano/list/status", max_age_s=0)
        items = _flatten_status_items(resp["body"])
        source_url = resp.get("source_url") or f"{settings.magma_url}/api/v2/volcano/list/status"
        fetched_at = resp.get("fetched_at") or _iso_now()
        seen_codes: set[str] = set()
        for item in items:
            code = _pick(item, "ga_code", "code", "volcano_code")
            name = _pick(item, "ga_nama_gapi", "nama", "name")
            if not code and name:
                row = con.execute("SELECT code FROM volcano WHERE lower(nama)=lower(?) LIMIT 1", (str(name),)).fetchone()
                code = row["code"] if row else None
            if not code:
                continue
            code = str(code)
            seen_codes.add(code)
            level = _extract_level(item)
            nama_level = _extract_level_name(item)
            tanggal = _pick(item, "tanggal", "date", "periode")
            con.execute("UPDATE volcano_status_snapshot SET is_current=0 WHERE code=? AND is_current=1", (code,))
            con.execute(
                """
                INSERT INTO volcano_status_snapshot(code, level, nama_level, tanggal, source_url, fetched_at, raw_json, is_current)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (code, level, nama_level, tanggal, source_url, fetched_at, json.dumps(item, ensure_ascii=False)),
            )
            if name:
                con.execute(
                    "INSERT OR IGNORE INTO volcano(code, nama, updated_at) VALUES (?,?,?)",
                    (code, str(name), _iso_now()),
                )
            elif code:
                con.execute("INSERT OR IGNORE INTO volcano(code, nama, updated_at) VALUES (?,?,?)", (code, code, _iso_now()))
            count += 1
        con.commit()
        _finish_run(con, run_id, "ok", count)
        return {"job": "volcano_status", "count": count, "source_url": source_url, "fetched_at": fetched_at}
    except Exception as e:
        _finish_run(con, run_id, "error", count, error=type(e).__name__)
        raise
    finally:
        client.close()
        con.close()


def _extract_var_items(body: Any) -> list[dict[str, Any]]:
    items = _extract_list(body, "data", "results", "var", "items")
    if items:
        return items
    if isinstance(body, dict):
        data = body.get("data")
        if isinstance(data, dict) and ("laporan_terakhir" in data or "noticenumber" in data):
            return [data]
        if "laporan_terakhir" in body or "noticenumber" in body:
            return [body]
    return []


def _upsert_var(con, item: dict[str, Any], source_url: str, fetched_at: str) -> str | None:
    ga = item.get("gunung_api") or item.get("volcano") or {}
    lap = item.get("laporan_terakhir") or item
    code = _pick(ga, "code", "ga_code") or _pick(item, "code", "ga_code")
    noticenumber = _pick(lap, "noticenumber", "notice_number") or _pick(item, "noticenumber")
    if not code or not noticenumber:
        return None
    code = str(code)
    noticenumber = str(noticenumber)
    if ga.get("nama") or ga.get("name") or ga.get("ga_nama_gapi"):
        con.execute(
            "INSERT OR IGNORE INTO volcano(code, nama, updated_at) VALUES (?,?,?)",
            (code, str(_pick(ga, "nama", "name", "ga_nama_gapi", default=code)), _iso_now()),
        )
    con.execute(
        """
        INSERT INTO var_report(noticenumber, code, tanggal, periode, jenis_laporan, dibuat_oleh, visual_json, klimatologi_json, gempa_json, rekomendasi, status_level, source_url, fetched_at, raw_json)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(noticenumber) DO UPDATE SET
          code=excluded.code,
          tanggal=excluded.tanggal,
          periode=excluded.periode,
          jenis_laporan=COALESCE(excluded.jenis_laporan, var_report.jenis_laporan),
          dibuat_oleh=excluded.dibuat_oleh,
          visual_json=excluded.visual_json,
          klimatologi_json=excluded.klimatologi_json,
          gempa_json=excluded.gempa_json,
          rekomendasi=excluded.rekomendasi,
          status_level=excluded.status_level,
          source_url=excluded.source_url,
          fetched_at=excluded.fetched_at,
          raw_json=excluded.raw_json
        """,
        (
            noticenumber,
            code,
            _pick(lap, "tanggal", "issued_at", "date"),
            _pick(lap, "periode", "period"),
            _pick(lap, "jenis_laporan", "type"),
            _pick(lap, "dibuat_oleh", "author", "creator"),
            json.dumps(_pick(lap, "visual", default=None), ensure_ascii=False),
            json.dumps(_pick(lap, "klimatologi", default=None), ensure_ascii=False),
            json.dumps(_pick(lap, "gempa", default=None), ensure_ascii=False),
            _pick(lap, "rekomendasi", "recommendation"),
            ga.get("status") if isinstance(ga.get("status"), int) else _extract_level(item),
            source_url,
            fetched_at,
            json.dumps(item, ensure_ascii=False),
        ),
    )
    return noticenumber


def ingest_latest_var(db_path: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    con = connect(db_path or settings.db_path)
    run_id = _begin_run(con, "var_latest")
    count = 0
    client = MagmaClient(MagmaConfig.from_env(db_path=db_path or settings.db_path))
    try:
        resp = client.get("/api/v2/volcano/var", max_age_s=0)
        items = _extract_var_items(resp["body"])
        source_url = resp.get("source_url") or f"{settings.magma_url}/api/v2/volcano/var"
        fetched_at = resp.get("fetched_at") or _iso_now()
        for item in items:
            if _upsert_var(con, item, source_url, fetched_at):
                count += 1
        con.commit()
        _finish_run(con, run_id, "ok", count)
        return {"job": "var_latest", "count": count}
    except Exception as e:
        _finish_run(con, run_id, "error", count, error=type(e).__name__)
        raise
    finally:
        client.close()
        con.close()


def backfill_var(code: str, start_date: str = "2015-05-01", db_path: str | None = None, max_pages: int = 500) -> dict[str, Any]:
    """Backfill arsip VAR per gunung. Dapat dilanjutkan via kursor di ingest_run."""
    settings = get_settings()
    con = connect(db_path or settings.db_path)
    row = con.execute(
        "SELECT kursor_json FROM ingest_run WHERE job=? AND status IN ('ok','stopped','error') ORDER BY id DESC LIMIT 1",
        (f"var_backfill:{code}",),
    ).fetchone()
    page = 1
    if row and row["kursor_json"]:
        try:
            page = int(json.loads(row["kursor_json"]).get("next_page", 1))
        except Exception:
            page = 1
    run_id = _begin_run(con, f"var_backfill:{code}", {"code": code, "start_page": page})
    count = 0
    client = MagmaClient(MagmaConfig.from_env(db_path=db_path or settings.db_path))
    try:
        while page <= max_pages:
            if not client.can_spend(1):
                _finish_run(con, run_id, "stopped", count, kursor={"next_page": page, "reason": "quota_soft_limit"})
                return {"job": "var_backfill", "code": code, "count": count, "stopped_at_page": page, "reason": "quota_soft_limit"}
            resp = client.get(f"/api/v2/volcano/var/{code}", {"page": page}, max_age_s=24 * 3600)
            items = _extract_var_items(resp["body"])
            if not items:
                _finish_run(con, run_id, "ok", count, kursor={"next_page": page, "done": True})
                return {"job": "var_backfill", "code": code, "count": count, "done": True}
            source_url = resp.get("source_url") or f"{settings.magma_url}/api/v2/volcano/var/{code}"
            fetched_at = resp.get("fetched_at") or _iso_now()
            oldest = None
            for item in items:
                nn = _upsert_var(con, item, source_url, fetched_at)
                if nn:
                    count += 1
                lap = (item.get("laporan_terakhir") or item)
                t = _pick(lap, "tanggal", "issued_at", "date")
                if t and (oldest is None or str(t) < str(oldest)):
                    oldest = str(t)
            con.commit()
            page += 1
            _finish_run(con, run_id, "running", count, kursor={"next_page": page, "oldest": oldest})
            if oldest and oldest < start_date:
                _finish_run(con, run_id, "ok", count, kursor={"next_page": page, "done": True, "oldest": oldest})
                return {"job": "var_backfill", "code": code, "count": count, "done": True, "oldest": oldest}
        _finish_run(con, run_id, "stopped", count, kursor={"next_page": page, "reason": "max_pages"})
        return {"job": "var_backfill", "code": code, "count": count, "stopped_at_page": page}
    except Exception as e:
        _finish_run(con, run_id, "error", count, error=type(e).__name__, kursor={"next_page": page})
        raise
    finally:
        client.close()
        con.close()


def ingest_regions(db_path: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    con = connect(db_path or settings.db_path)
    run_id = _begin_run(con, "regions")
    count = 0
    client = MagmaClient(MagmaConfig.from_env(db_path=db_path or settings.db_path))
    try:
        prov = client.get("/api/v2/area/provinces", max_age_s=7 * 24 * 3600)
        provinces = _extract_list(prov["body"], "data", "results", "items")
        for p in provinces:
            pid = str(_pick(p, "id", "province_id", "code", default=""))
            nama = _pick(p, "name", "nama", "province", default="")
            if not pid or not nama:
                continue
            con.execute("INSERT OR REPLACE INTO region(id, jenis, nama, parent_id) VALUES (?,?,?,NULL)", (pid, "province", str(nama)))
            count += 1
            # cities per province
            try:
                cities_resp = client.get("/api/v2/area/cities", {"province_id": pid}, max_age_s=7 * 24 * 3600)
            except Exception:
                continue
            cities = _extract_list(cities_resp["body"], "data", "results", "items")
            for c in cities:
                cid = str(_pick(c, "id", "city_id", "code", default=""))
                cnama = _pick(c, "name", "nama", "city", default="")
                if cid and cnama:
                    con.execute("INSERT OR REPLACE INTO region(id, jenis, nama, parent_id) VALUES (?,?,?,?)", (cid, "city", str(cnama), pid))
                    count += 1
        con.commit()
        _finish_run(con, run_id, "ok", count)
        return {"job": "regions", "count": count}
    except Exception as e:
        _finish_run(con, run_id, "error", count, error=type(e).__name__)
        raise
    finally:
        client.close()
        con.close()


def _upsert_ground_movement(con, item: dict[str, Any], source_url: str, fetched_at: str) -> str | None:
    gm_id = str(_pick(item, "id", "gm_id", "code", default="") or "")
    if not gm_id:
        return None
    con.execute(
        """
        INSERT INTO ground_movement(id, judul, provinsi_id, provinsi, city_id, kabupaten_kota, kecamatan, kelurahan, tanggal, deskripsi, kerentanan, rekomendasi_ringkas, source_url, fetched_at, raw_json)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET
          judul=excluded.judul,
          provinsi_id=COALESCE(excluded.provinsi_id, ground_movement.provinsi_id),
          provinsi=COALESCE(excluded.provinsi, ground_movement.provinsi),
          city_id=COALESCE(excluded.city_id, ground_movement.city_id),
          kabupaten_kota=COALESCE(excluded.kabupaten_kota, ground_movement.kabupaten_kota),
          kecamatan=COALESCE(excluded.kecamatan, ground_movement.kecamatan),
          kelurahan=COALESCE(excluded.kelurahan, ground_movement.kelurahan),
          tanggal=COALESCE(excluded.tanggal, ground_movement.tanggal),
          deskripsi=COALESCE(excluded.deskripsi, ground_movement.deskripsi),
          kerentanan=COALESCE(excluded.kerentanan, ground_movement.kerentanan),
          rekomendasi_ringkas=COALESCE(excluded.rekomendasi_ringkas, ground_movement.rekomendasi_ringkas),
          source_url=excluded.source_url,
          fetched_at=excluded.fetched_at,
          raw_json=excluded.raw_json
        """,
        (
            gm_id,
            _pick(item, "title", "judul", "name"),
            _pick(item, "province_id", "provinsi_id"),
            _pick(item, "province", "provinsi", "province_name"),
            _pick(item, "city_id", "kabupaten_id"),
            _pick(item, "city", "kabupaten_kota", "city_name"),
            _pick(item, "district", "kecamatan", "district_name"),
            _pick(item, "village", "kelurahan", "village_name"),
            _pick(item, "date", "tanggal", "issued_at"),
            _pick(item, "description", "deskripsi"),
            _pick(item, "vulnerability", "kerentanan"),
            _pick(item, "recommendation", "rekomendasi", "rekomendasi_ringkas"),
            source_url,
            fetched_at,
            json.dumps(item, ensure_ascii=False),
        ),
    )
    # rekomendasi detail bisa berupa list
    recs = _pick(item, "recommendations", "rekomendasi_detail", default=None)
    if isinstance(recs, list):
        con.execute("DELETE FROM ground_movement_rekomendasi WHERE gm_id=?", (gm_id,))
        for i, r in enumerate(recs, start=1):
            txt = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
            con.execute("INSERT OR REPLACE INTO ground_movement_rekomendasi(gm_id, urutan, teks_html) VALUES (?,?,?)", (gm_id, i, txt))
    elif isinstance(recs, str) and recs.strip():
        con.execute("DELETE FROM ground_movement_rekomendasi WHERE gm_id=?", (gm_id,))
        con.execute("INSERT OR REPLACE INTO ground_movement_rekomendasi(gm_id, urutan, teks_html) VALUES (?,?,?)", (gm_id, 1, recs))
    return gm_id


def ingest_ground_movements(db_path: str | None = None, max_pages: int = 10) -> dict[str, Any]:
    settings = get_settings()
    con = connect(db_path or settings.db_path)
    run_id = _begin_run(con, "ground_movements")
    count = 0
    client = MagmaClient(MagmaConfig.from_env(db_path=db_path or settings.db_path))
    try:
        # Coba endpoint daftar; parameter bisa berbeda, jadi fallback beberapa pola.
        items: list[dict[str, Any]] = []
        source_url = f"{settings.magma_url}/api/v2/ground-movement"
        fetched_at = _iso_now()
        for params in ({"page": 1}, None):
            try:
                resp = client.get("/api/v2/ground-movement", params, max_age_s=3600)
                items = _extract_list(resp["body"], "data", "results", "items")
                source_url = resp.get("source_url") or source_url
                fetched_at = resp.get("fetched_at") or fetched_at
                if items:
                    break
            except Exception:
                continue
        # jika ada pagination model lain, coba page loop ringan
        if not items:
            _finish_run(con, run_id, "ok", 0, kursor={"note": "no_items_or_endpoint_variant"})
            return {"job": "ground_movements", "count": 0}
        for item in items:
            if _upsert_ground_movement(con, item, source_url, fetched_at):
                count += 1
        # coba detail untuk item yang baru (batasi agar aman kuota)
        for item in items[:20]:
            gm_id = _pick(item, "id", "gm_id", "code")
            if not gm_id:
                continue
            if not client.can_spend(1):
                break
            try:
                d = client.get(f"/api/v2/ground-movement/{gm_id}", max_age_s=24 * 3600)
                body = d.get("body")
                detail = body.get("data") if isinstance(body, dict) and isinstance(body.get("data"), dict) else (body if isinstance(body, dict) else None)
                if detail:
                    _upsert_ground_movement(con, detail, d.get("source_url") or source_url, d.get("fetched_at") or fetched_at)
            except Exception:
                continue
        con.commit()
        _finish_run(con, run_id, "ok", count)
        return {"job": "ground_movements", "count": count}
    except Exception as e:
        _finish_run(con, run_id, "error", count, error=type(e).__name__)
        raise
    finally:
        client.close()
        con.close()
