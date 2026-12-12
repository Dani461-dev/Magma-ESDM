from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from lensa.magma_client import MagmaClient, MagmaConfig

from ..config import get_settings
from ..db import connect

UTC = timezone.utc


def _iso_now() -> str:
    return datetime.now(UTC).isoformat()


def _level_key(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, dict):
        # coba beberapa bentuk umum
        for k in ("level", "status", "ga_status", "activity_level", "nama_level"):
            if k in value and value[k] is not None:
                v = value[k]
                if isinstance(v, str) and v.strip().isdigit():
                    return v.strip()
                return str(v)
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, str) and value.strip().isdigit():
        return value.strip()
    return str(value)


def evaluate_sources(values_by_source: dict[str, Any]) -> tuple[str, str | None]:
    """Bandingkan nilai status antar sumber. Sama => ok, beda => mismatch."""
    normalized = {k: _level_key(v) for k, v in values_by_source.items() if v is not None}
    if len(normalized) < 2:
        return "unavailable", "Sumber status tidak cukup untuk dibandingkan."
    vals = list(normalized.values())
    if all(v == vals[0] for v in vals):
        return "ok", None
    return "mismatch", "Nilai status berbeda antar sumber."


def record_conformity(code: str, values_by_source: dict[str, Any], db_path: str | None = None) -> dict[str, Any]:
    hasil, catatan = evaluate_sources(values_by_source)
    con = connect(db_path)
    try:
        con.execute(
            "INSERT INTO conformity_log(waktu, code, hasil, nilai_per_sumber_json, catatan) VALUES (?,?,?,?,?)",
            (_iso_now(), code, hasil, json.dumps(values_by_source, ensure_ascii=False), catatan),
        )
        con.commit()
        return {"code": code, "hasil": hasil, "catatan": catatan, "nilai_per_sumber": values_by_source}
    finally:
        con.close()


def _index_by_code(items: Any) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if isinstance(items, list):
        seq = items
    elif isinstance(items, dict):
        # sometimes {"data":[...]} or {"MERAPI":{...}}
        if isinstance(items.get("data"), list):
            seq = items["data"]
        else:
            # dict keyed by code?
            for k, v in items.items():
                if isinstance(v, dict) and ("level" in v or "status" in v or "ga_status" in v):
                    out[str(k)] = v
            return out
    else:
        return out
    for it in seq:
        if not isinstance(it, dict):
            continue
        code = it.get("ga_code") or it.get("code") or it.get("volcano_code")
        name = it.get("ga_nama_gapi") or it.get("name") or it.get("nama")
        if code:
            out[str(code)] = it
        elif name:
            out[str(name).upper()] = it
    return out


def _extract_status_value(item: dict[str, Any] | None) -> Any:
    if not item:
        return None
    for k in ("ga_status", "level", "status_level", "activity_level", "status"):
        if k in item and item[k] is not None:
            return item[k]
    period = item.get("period")
    if isinstance(period, dict):
        for k in ("level", "status"):
            if k in period and period[k] is not None:
                return period[k]
    return None


def run_conformity_check(db_path: str | None = None) -> dict[str, Any]:
    """Ambil 4 sumber status MAGMA dan bandingkan per gunung.

    Sumber:
    - /api/v2/volcano/list/status
    - /api/v2/home/esdm
    - /api/v2/geohazard-dashboard/gunung-api
    - /api/v2/volcano/var (status dari laporan terbaru per gunung)

    Jika sumber tidak bisa diambil, dicatat sebagai unavailable pada sumber tsb.
    """
    settings = get_settings()
    db = db_path or settings.db_path
    client = MagmaClient(MagmaConfig.from_env(db_path=db))
    results = {"checked": 0, "ok": 0, "mismatch": 0, "unavailable": 0, "errors": []}
    try:
        sources: dict[str, dict[str, dict[str, Any]]] = {}
        source_errors: dict[str, str] = {}
        endpoints = {
            "volcano_list_status": ("/api/v2/volcano/list/status", None, 0),
            "home_esdm": ("/api/v2/home/esdm", None, 0),
            "geohazard_dashboard": ("/api/v2/geohazard-dashboard/gunung-api", None, 0),
            "var_latest": ("/api/v2/volcano/var", None, 0),
        }
        for name, (path, params, max_age) in endpoints.items():
            try:
                r = client.get(path, params, max_age_s=max_age)
                body = r.get("body")
                # var_latest bisa berisi list item per gunung; normalisasi
                if name == "var_latest":
                    indexed: dict[str, dict[str, Any]] = {}
                    items = body if isinstance(body, list) else (body.get("data") if isinstance(body, dict) else [])
                    if isinstance(items, list):
                        for it in items:
                            if not isinstance(it, dict):
                                continue
                            ga = it.get("gunung_api") or {}
                            code = ga.get("code") or it.get("code")
                            if code:
                                indexed[str(code)] = {"status": ga.get("status"), "nama_level": ga.get("status_text") or ga.get("nama_status")}
                    sources[name] = indexed
                else:
                    sources[name] = _index_by_code(body)
            except Exception as e:
                source_errors[name] = type(e).__name__
                sources[name] = {}
                results["errors"].append({"source": name, "error": type(e).__name__})

        # kumpulkan semua kode yang dikenal
        con = connect(db)
        try:
            codes = [r["code"] for r in con.execute("SELECT code FROM volcano").fetchall()]
        finally:
            con.close()
        # fallback: union dari sumber
        if not codes:
            all_codes = set()
            for idx in sources.values():
                all_codes.update([k for k in idx.keys() if len(k) <= 10])
            codes = sorted(all_codes)

        for code in codes:
            values = {}
            for name, idx in sources.items():
                item = idx.get(code) or idx.get(code.upper())
                if item is None and name != "var_latest":
                    # coba match by name
                    pass
                val = _extract_status_value(item)
                if val is not None:
                    values[name] = val
                elif name in source_errors:
                    values[name] = {"error": source_errors[name]}
            if not values:
                continue
            rec = record_conformity(code, values, db_path=db)
            results["checked"] += 1
            results[rec["hasil"]] = results.get(rec["hasil"], 0) + 1
        return results
    finally:
        client.close()
