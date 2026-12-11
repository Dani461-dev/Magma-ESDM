"""Tarik satu sampel dari setiap bagian MAGMA API untuk melihat bentuk datanya.

Hemat kuota: login sekali (token disimpan di .token.json), ~18 panggilan,
jeda 1,5 detik antar panggilan, berhenti total kalau kena 429.
Hasil mentah: samples/NN_nama.json (+ metadata endpoint dan waktu ambil).
"""
import json
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BASE = "https://vsi.esdm.go.id/data"
TOKEN_FILE = ROOT / ".token.json"
OUT = ROOT / "samples"
OUT.mkdir(exist_ok=True)

client = httpx.Client(base_url=BASE, timeout=60)
calls = 0


class Stop(Exception):
    pass


def get_token():
    if TOKEN_FILE.exists():
        cached = json.loads(TOKEN_FILE.read_text())
        if cached.get("expired_at", "") >= date.today().isoformat():
            print("Pakai token tersimpan (berlaku s.d.", cached["expired_at"], ")")
            return cached["token"]
    print("Login ...")
    r = client.post(
        "/api/login/stakeholder",
        params={
            "app_id": os.environ["MAGMA_APP_ID"],
            "secret_key": os.environ["MAGMA_SECRET_KEY"],
        },
    )
    if r.status_code != 200:
        raise Stop(f"Login gagal: HTTP {r.status_code} {r.text[:200]} "
                   f"Retry-After={r.headers.get('Retry-After')}")
    data = r.json()
    TOKEN_FILE.write_text(json.dumps(
        {"token": data["token"], "expired_at": data["expired_at"]}))
    print("Login OK, token berlaku s.d.", data["expired_at"])
    return data["token"]


def fetch(name, path, params=None, auth=True, kind="json"):
    global calls
    time.sleep(1.5)
    headers = {"Authorization": f"Bearer {TOKEN}"} if auth else {}
    r = client.get(path, params=params, headers=headers)
    calls += 1
    print(f"[{calls:02d}] {r.status_code} {path} {params or ''}")
    if r.status_code == 429:
        raise Stop(f"429 di {path}, Retry-After={r.headers.get('Retry-After')}. Berhenti.")
    if r.status_code == 401:
        TOKEN_FILE.unlink(missing_ok=True)
        raise Stop("401: token ditolak. Token lokal dihapus; coba lagi >1 jam setelah login terakhir.")
    meta = {
        "source_endpoint": path,
        "params": params,
        "status_code": r.status_code,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "content_type": r.headers.get("content-type"),
    }
    if kind == "json":
        try:
            body = r.json()
        except ValueError:
            body = r.text
        (OUT / f"{name}.json").write_text(
            json.dumps({"_meta": meta, "body": body}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        return body if r.status_code == 200 else None
    ext = {"xml": "xml", "png": "png"}[kind]
    (OUT / f"{name}.{ext}").write_bytes(r.content)
    (OUT / f"{name}.meta.json").write_text(json.dumps(meta, indent=2))
    return r.content


def find(items, key, value):
    for it in items or []:
        if str(it.get(key, "")).strip().lower() == value.lower():
            return it
    return None


def as_list(body):
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for k in ("data", "result", "results"):
            if isinstance(body.get(k), list):
                return body[k]
    return []


def main():
    today = date.today().isoformat()

    # --- Gunung api: status ---
    volcanoes = fetch("01_volcano_list", "/api/v2/volcano/list")
    fetch("02_volcano_status_date", "/api/v2/volcano/list/status-date")
    fetch("03_volcano_status_summary", "/api/v2/volcano/list/status")

    # --- Gunung api: laporan aktivitas (VAR) ---
    fetch("04_var_latest", "/api/v2/volcano/var")
    semeru = find(as_list(volcanoes), "ga_nama_gapi", "Semeru")
    code = semeru["ga_code"] if semeru else None
    print("Kode Semeru:", code)
    if code:
        var_page = fetch("05_var_semeru_page1", f"/api/v2/volcano/var/{code}", {"page": 1})
        fetch("06_var_semeru_filter", "/api/v2/volcano/var/filter",
              {"code": code, "start_date": "2026-12-01", "end_date": today})
        first = as_list(var_page)[0] if as_list(var_page) else None
        nn = None
        if first:
            nn = (first.get("laporan_terakhir") or {}).get("noticenumber") or first.get("noticenumber")
        if nn:
            fetch("07_var_semeru_one", f"/api/v2/volcano/var/{code}/{nn}")

    fetch("08_ven_latest", "/api/v2/volcano/ven/latest")

    # --- Wilayah ---
    provinces = fetch("09_area_provinces", "/api/v2/area/provinces")
    jabar = None
    for p in as_list(provinces):
        if "jawa barat" in json.dumps(p, ensure_ascii=False).lower():
            jabar = p
            break
    prov_id = None
    if jabar:
        prov_id = jabar.get("id") or jabar.get("province_id") or jabar.get("code")
    print("ID Jawa Barat:", prov_id)
    garut_id = None
    if prov_id:
        cities = fetch("10_area_cities_jabar", f"/api/v2/area/provinces/{prov_id}/cities")
        for c in as_list(cities):
            if "garut" in json.dumps(c, ensure_ascii=False).lower():
                garut_id = c.get("id") or c.get("city_id") or c.get("code")
                break
        print("ID Garut:", garut_id)
        if garut_id:
            fetch("11_area_districts_garut", f"/api/v2/area/cities/{garut_id}/districts")

    # --- Gerakan tanah ---
    fetch("12_gm_list_page1", "/api/v2/ground-movement", {"page": 1})
    fetch("13_gm_latest", "/api/v2/ground-movement/latest")
    gm_id = None
    if prov_id and garut_id:
        garut_gm = fetch("14_gm_filter_garut", "/api/v2/ground-movement/filter",
                         {"province_id": prov_id, "city_id": garut_id, "page": 1})
        lst = as_list(garut_gm)
        gm_id = lst[0].get("id") if lst else None
    if gm_id:
        fetch("15_gm_detail_garut", f"/api/v2/ground-movement/{gm_id}")

    # --- Gempa bumi & dasbor ---
    fetch("16_eq_latest", "/api/v2/earthquake-tsunami/latest")
    fetch("17_dashboard_rektek", "/api/v2/geohazard-dashboard/rektek")

    # --- Publik (tanpa token) ---
    fetch("18_cap_feed", "/api/public/cap/feed", auth=False, kind="xml")
    fetch("19_wms_featureinfo_garut", "/api/public/geohazard/map-layer/wms", {
        "service": "WMS", "version": "1.1.1", "request": "GetFeatureInfo",
        "layers": "pmbgi:zkgt_indonesia", "query_layers": "pmbgi:zkgt_indonesia",
        "styles": "", "srs": "EPSG:4326",
        "bbox": "107.695,-7.475,107.705,-7.465",
        "width": 101, "height": 101, "x": 50, "y": 50,
        "info_format": "application/json",
    }, auth=False)


if __name__ == "__main__":
    try:
        TOKEN = get_token()
        main()
    except Stop as e:
        print("BERHENTI:", e)
        sys.exit(1)
    finally:
        print(f"Total panggilan data: {calls}")
