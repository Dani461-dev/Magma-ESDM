from __future__ import annotations

import re
from typing import Any

# Pemeriksa kata terlarang untuk teks BUATAN Lensa (Bagian 6.6).
#
# Aturan: teks Lensa tidak boleh memuat prediksi, kesimpulan aman/berbahaya,
# atau nama level resmi di luar kolom status. Kutipan asli PVMBG/MAGMA selalu
# dikecualikan (tandai dengan is_verbatim=True).
#
# Ini QA internal — bukan sensor terhadap isi resmi MAGMA.

# Kata/ frasa yang dilarang muncul pada teks turunan Lensa.
FORBIDDEN_TERMS: tuple[str, ...] = (
    "prediksi",
    "prediktif",
    "diprediksi",
    "memprediksi",
    "diramalkan",
    "akan meletus",
    "akan erupsi",
    "berbahaya",
    "tidak berbahaya",
    "pasti aman",
    "dijamin aman",
    "bebas bahaya",
    "meningkat",
    "menurun",
)

# Nama level resmi: hanya boleh di kolom status, bukan di narasi turunan.
LEVEL_TERMS: tuple[str, ...] = (
    "awas",
    "siaga",
    "waspada",
    "normal",
)

_LEVEL_WHITELIST_CONTEXT = (
    "level",
    "status",
    "kolom",
)

def _word_pattern(term: str) -> re.Pattern[str]:
    # \b aman untuk frasa multi-kata pada spasi tunggal.
    return re.compile(r"(?<![a-z0-9])" + re.escape(term).replace(r"\ ", r"\s+") + r"(?![a-z0-9])", re.IGNORECASE)

_COMPILED = [(term, _word_pattern(term)) for term in FORBIDDEN_TERMS]
_LEVEL_COMPILED = [(term, _word_pattern(term)) for term in LEVEL_TERMS]

def scan(text: str | None, *, is_verbatim: bool = False, allow_levels: bool = True) -> list[dict[str, Any]]:
    """Return forbidden-term findings for a single string.

    is_verbatim=True (kutipan asli PVMBG/MAGMA) skips all checks.
    """
    if not text or is_verbatim:
        return []

    findings: list[dict[str, Any]] = []
    for term, pattern in _COMPILED:
        for match in pattern.finditer(text):
            findings.append({
                "kata": term,
                "jenis": "terlarang",
                "posisi": match.start(),
                "konteks": _context(text, match.start(), match.end()),
            })

    if not allow_levels:
        in_status_context = bool(re.search(r"\b(level|status|kolom)\b", text.lower()))
        if not in_status_context:
            for term, pattern in _LEVEL_COMPILED:
                for match in pattern.finditer(text):
                    findings.append({
                        "kata": term,
                        "jenis": "level_di_narasi",
                        "posisi": match.start(),
                        "konteks": _context(text, match.start(), match.end()),
                    })

    findings.sort(key=lambda item: item["posisi"])
    return findings

def _context(text: str, start: int, end: int, pad: int = 32) -> str:
    left = max(0, start - pad)
    right = min(len(text), end + pad)
    snippet = text[left:right].replace("\n", " ").strip()
    return ("…" if left > 0 else "") + snippet + ("…" if right < len(text) else "")

def scan_many(items: list[tuple[str, str]], *, allow_levels: bool = True) -> dict[str, Any]:
    """Scan named generated strings.

    items: list of (label, text).
    """
    per_item: list[dict[str, Any]] = []
    total = 0
    for label, text in items:
        findings = scan(text, allow_levels=allow_levels)
        total += len(findings)
        if findings:
            per_item.append({"label": label, "jumlah": len(findings), "temuan": findings})
    return {
        "total": total,
        "bersih": total == 0,
        "hasil": per_item,
        "catatan": (
            "Pemeriksa kata terlarang untuk teks buatan Lensa. Kutipan asli MAGMA/PVMBG "
            "tidak diperiksa."
        ),
    }
