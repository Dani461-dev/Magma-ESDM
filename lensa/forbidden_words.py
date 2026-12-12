"""Pemeriksa kata terlarang untuk teks buatan Lensa.

Dipakai di tes/CI untuk field catatan_lensa/template.
Teks MAGMA (verbatim) tidak diperiksa oleh modul ini.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

FORBIDDEN = [
    "prediksi",
    "diprediksi",
    "akan terjadi",
    "pasti",
    "aman",
    "tidak berbahaya",
    "berbahaya",
    "tingkat bahaya",
    "rawan",
    "paling rawan",
    "paling aman",
    "zona merah buatan",
    "peringatan dini",
    "early warning",
    "meningkat",
    "menurun",
    "stabil",
    "membaik",
    "memburuk",
    "normal",
]


def find_forbidden(text: str) -> list[str]:
    found = []
    lower = text.lower()
    for word in FORBIDDEN:
        pattern = rf"\b{re.escape(word.lower())}\b" if " " not in word else re.escape(word.lower())
        if re.search(pattern, lower):
            found.append(word)
    return found


def scan_paths(paths: list[Path]) -> list[tuple[Path, list[str]]]:
    problems = []
    for path in paths:
        if path.is_dir():
            for p in sorted(path.rglob("*")):
                if p.is_file() and p.suffix.lower() in {".md", ".txt", ".html", ".jinja", ".j2"}:
                    problems.extend(scan_paths([p]))
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        found = find_forbidden(text)
        if found:
            problems.append((path, found))
    return problems


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print("Usage: python -m lensa.forbidden_words <path> [path...]")
        return 2
    paths = [Path(a) for a in argv]
    problems = scan_paths(paths)
    if not problems:
        print("OK: tidak ada kata terlarang")
        return 0
    for path, found in problems:
        print(f"TERLARANG: {path}: {', '.join(found)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
