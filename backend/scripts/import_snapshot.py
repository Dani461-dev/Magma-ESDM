"""Salin kajian, gazetir desa, dan fasilitas dari data/snapshot.sqlite ke DB backend.

Backend melakukannya otomatis saat start bila tabelnya kosong. Skrip ini menimpa ulang
semuanya (mis. setelah tim data memperbarui arsip).

Usage (from backend/): python scripts/import_snapshot.py [path/to/snapshot.sqlite]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.impor_snapshot import impor  # noqa: E402


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    hasil = impor(path, paksa=True)
    print(hasil)
    return 0 if not hasil.get("pesan") else 1


if __name__ == "__main__":
    raise SystemExit(main())
