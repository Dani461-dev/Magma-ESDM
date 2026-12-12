"""Pull ground-movement studies into the local `kajian` table.

Usage (from backend/):
    .venv/bin/python scripts/sync_kajian.py --max-pages 3 --with-details
    .venv/bin/python scripts/sync_kajian.py --search Garut --max-pages 5 --with-details
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402
from app.gateway import gateway  # noqa: E402
from app.services.kajian import is_relocation  # noqa: E402


def _merge_detail(item: dict, detail_payload: dict) -> dict:
    inner = (detail_payload or {}).get("data") or {}
    report = inner.get("laporan") or {}
    merged = dict(item)
    for key in (
        "judul",
        "local_date",
        "local_time",
        "local_datetime",
        "iso_datetime",
        "deskripsi",
        "latitude",
        "longitude",
        "provinsi",
        "kabupaten_kota",
        "kecamatan",
        "kelurahan",
    ):
        if report.get(key) is not None:
            merged[key] = report.get(key)
    recommendations = inner.get("rekomendasi")
    if isinstance(recommendations, list) and recommendations:
        merged["rekomendasi"] = " ".join(str(r) for r in recommendations)
    return merged


def _row(item: dict) -> dict:
    title = item.get("judul")
    description = item.get("deskripsi")
    return {
        "id": item.get("id"),
        "judul": title,
        "local_datetime": item.get("local_datetime"),
        "iso_datetime": item.get("iso_datetime"),
        "tanggal": item.get("local_date")
        or (item.get("local_datetime") or "")[:10]
        or None,
        "lat": item.get("latitude"),
        "lon": item.get("longitude"),
        "provinsi": item.get("provinsi"),
        "kabupaten": item.get("kabupaten_kota") or item.get("kabupaten"),
        "kecamatan": item.get("kecamatan"),
        "deskripsi": description,
        "kerentanan": item.get("kerentanan"),
        "rekomendasi": item.get("rekomendasi"),
        "url": item.get("url"),
        "is_relokasi": is_relocation(title, description),
        "raw": item,
    }


async def run(args: argparse.Namespace) -> int:
    filters = args.search or args.province_id or args.city_id or args.start_date or args.end_date
    endpoint = "/api/v2/ground-movement/filter" if filters else "/api/v2/ground-movement"
    stored = 0
    detail_failures = 0

    for page in range(1, args.max_pages + 1):
        params: dict[str, str | int] = {"page": page}
        if args.search:
            params["search"] = args.search
        if args.province_id:
            params["province_id"] = args.province_id
        if args.city_id:
            params["city_id"] = args.city_id
        if args.start_date:
            params["start_date"] = args.start_date
        if args.end_date:
            params["end_date"] = args.end_date

        result = await gateway.fetch_json(endpoint, params, ttl=300)
        payload = result["data"] or {}
        items = payload.get("data") or []
        if not items:
            break

        for item in items:
            merged = item
            if args.with_details and item.get("id"):
                try:
                    detail = await gateway.fetch_json(
                        f"/api/v2/ground-movement/{item['id']}", ttl=3600
                    )
                    merged = _merge_detail(item, detail["data"])
                except Exception as exc:  # noqa: BLE001
                    detail_failures += 1
                    print("  detail gagal", item.get("id"), exc, file=sys.stderr)
            db.upsert_kajian(_row(merged), result["fetched_at"])
            stored += 1

        print(f"halaman {page}: {len(items)} kajian")
        meta = payload.get("meta") or {}
        if page >= int(meta.get("last_page") or page):
            break

    print(f"selesai: {stored} kajian diproses, total tabel={db.count_kajian()}")
    if detail_failures:
        print(f"detail gagal: {detail_failures}", file=sys.stderr)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-pages", type=int, default=3)
    parser.add_argument("--with-details", action="store_true")
    parser.add_argument("--search")
    parser.add_argument("--province-id")
    parser.add_argument("--city-id")
    parser.add_argument("--start-date")
    parser.add_argument("--end-date")
    args = parser.parse_args()
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
