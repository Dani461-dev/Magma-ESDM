"""One-time OpenStreetMap facility pull for Garut & Lumajang (ODbL).

Usage (from backend/):
    .venv/bin/python scripts/fetch_osm_facilities.py
    .venv/bin/python scripts/fetch_osm_facilities.py --with-zones --zone-limit 20

Facility data is © OpenStreetMap contributors (ODbL) and is stored separately
from MAGMA data. Label it as "mungkin tidak lengkap" in the UI.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config, db  # noqa: E402
from app.wms import LAYER_ZKGT, feature_info  # noqa: E402

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

JENIS_MAP = {
    "hospital": "rumah_sakit",
    "clinic": "puskesmas_klinik",
    "school": "sekolah",
    "townhall": "kantor_desa",
    "assembly_point": "titik_kumpul",
}


def _query(bbox: tuple[float, float, float, float]) -> str:
    west, south, east, north = bbox
    area = f"{south},{west},{north},{east}"
    return f"""
[out:json][timeout:120];
(
  nwr["amenity"~"^(hospital|clinic|school|townhall)$"]({area});
  nwr["healthcare"]({area});
  nwr["emergency"="assembly_point"]({area});
);
out center tags;
"""


def _classify(tags: dict) -> str | None:
    healthcare = (tags.get("healthcare") or "").lower()
    if healthcare in ("hospital",):
        return "rumah_sakit"
    if healthcare in ("clinic", "doctor", "centre"):
        return "puskesmas_klinik"
    amenity = (tags.get("amenity") or "").lower()
    if amenity == "hospital":
        return "rumah_sakit"
    if amenity == "clinic":
        return "puskesmas_klinik"
    if amenity in ("school", "townhall"):
        return JENIS_MAP[amenity]
    if (tags.get("emergency") or "").lower() == "assembly_point":
        return "titik_kumpul"
    return None


async def _overpass(client: httpx.AsyncClient, bbox) -> list[dict]:
    last_error: Exception | None = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            response = await client.post(endpoint, data={"data": _query(bbox)})
            response.raise_for_status()
            return response.json().get("elements", [])
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"  {endpoint} gagal: {exc}", file=sys.stderr)
    raise last_error or RuntimeError("Overpass tidak tersedia")


def _center(element: dict) -> tuple[float | None, float | None]:
    center = element.get("center") or {}
    lat = element.get("lat", center.get("lat"))
    lon = element.get("lon", center.get("lon"))
    return lat, lon


async def run(args: argparse.Namespace) -> int:
    bboxes = []
    if args.area in ("garut", "both"):
        bboxes.append(config.GARUT_BBOX)
    if args.area in ("lumajang", "both"):
        bboxes.append(config.LUMAJANG_BBOX)

    collected: dict[str, dict] = {}
    headers = {"User-Agent": "LensaMAGMA/1.0 (hackathon facility pull)"}
    async with httpx.AsyncClient(timeout=180, headers=headers) as client:
        for bbox in bboxes:
            print("• Overpass", bbox)
            try:
                elements = await _overpass(client, bbox)
            except Exception as exc:  # noqa: BLE001
                print("  gagal:", exc, file=sys.stderr)
                continue
            for element in elements:
                tags = element.get("tags") or {}
                jenis = _classify(tags)
                if not jenis:
                    continue
                lat, lon = _center(element)
                if lat is None or lon is None:
                    continue
                osm_id = f"{element.get('type')}/{element.get('id')}"
                address = tags.get("addr:full") or " ".join(
                    part
                    for part in (
                        tags.get("addr:street"),
                        tags.get("addr:city"),
                    )
                    if part
                )
                collected[osm_id] = {
                    "id": f"osm:{osm_id}",
                    "osm_id": osm_id,
                    "jenis": jenis,
                    "nama": tags.get("name") or "(tanpa nama)",
                    "lat": lat,
                    "lon": lon,
                    "alamat": address or None,
                    "sumber": "OpenStreetMap contributors (ODbL)",
                }
            print(f"  {len(collected)} fasilitas terkumpul")

    if not collected:
        print("tidak ada fasilitas; tidak mengubah tabel", file=sys.stderr)
        return 1

    rows = list(collected.values())
    db.replace_fasilitas(rows)
    print(f"tersimpan {len(rows)} fasilitas (tabel={db.count_fasilitas()})")

    # ODbL: keep a separate GeoJSON copy.
    config.OSM_DIR.mkdir(parents=True, exist_ok=True)
    geojson = {
        "type": "FeatureCollection",
        "attribution": "© OpenStreetMap contributors (ODbL)",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [row["lon"], row["lat"]]},
                "properties": {
                    "nama": row["nama"],
                    "jenis": row["jenis"],
                    "alamat": row["alamat"],
                },
            }
            for row in rows
        ],
    }
    target = config.OSM_DIR / "fasilitas.geojson"
    target.write_text(json.dumps(geojson, ensure_ascii=False))
    print("GeoJSON:", target)

    if args.with_zones:
        health = [row for row in rows if row["jenis"] in ("rumah_sakit", "puskesmas_klinik")]
        print(f"• cek zona untuk {min(len(health), args.zone_limit)} fasilitas kesehatan")
        for row in health[: args.zone_limit]:
            try:
                info = await feature_info(LAYER_ZKGT, row["lat"], row["lon"])
                if info["attributes"]:
                    db.update_fasilitas_zona(row["id"], LAYER_ZKGT, info["attributes"][0])
            except Exception as exc:  # noqa: BLE001
                print("  zona gagal", row["id"], exc, file=sys.stderr)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--area", choices=["garut", "lumajang", "both"], default="both")
    parser.add_argument("--with-zones", action="store_true")
    parser.add_argument("--zone-limit", type=int, default=20)
    args = parser.parse_args()
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
