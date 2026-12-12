"""Import a Kemendagri village gazetteer CSV into the local `desa` table.

CSV columns (header required):
    kode,nama,provinsi,kabupaten,kecamatan,lat,lon

Check the dataset license before shipping it. The dataset is NOT bundled here.

Usage (from backend/): .venv/bin/python scripts/import_desa.py path/to/desa.csv
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    path = Path(sys.argv[1])
    if not path.exists():
        print("file tidak ada:", path, file=sys.stderr)
        return 1

    rows = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for record in reader:
            def number(key: str):
                value = (record.get(key) or "").strip()
                try:
                    return float(value) if value else None
                except ValueError:
                    return None

            rows.append(
                {
                    "kode": record.get("kode") or record.get("id"),
                    "nama": record.get("nama"),
                    "provinsi": record.get("provinsi"),
                    "kabupaten": record.get("kabupaten"),
                    "kecamatan": record.get("kecamatan"),
                    "lat": number("lat"),
                    "lon": number("lon"),
                }
            )

    inserted = db.upsert_desa(rows)
    print(f"diimpor {inserted} baris; total gazetir = {db.count_desa()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
