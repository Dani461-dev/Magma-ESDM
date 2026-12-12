from __future__ import annotations

import re
from typing import Any

_NUM = r"[0-9]+(?:[.,][0-9]+)?"

_EQ_RE = re.compile(
    r"(?P<count>\d+)\s+kali\s+gempa\s+(?P<type>.+?)\s+dengan\s+amplitudo\s+"
    r"(?P<amp_min>" + _NUM + r")\s*[-–—]\s*(?P<amp_max>" + _NUM + r")\s*mm"
    r"(?:.*?dominan\s+(?P<dominant>" + _NUM + r")\s*mm)?"
    r"(?:.*?lama\s+gempa\s+(?P<dur_min>" + _NUM + r")\s*[-–—]\s*"
    r"(?P<dur_max>" + _NUM + r")\s*detik)?",
    re.IGNORECASE,
)

_SINGLE_RE = re.compile(
    r"(?P<count>\d+)\s+kali\s+gempa\s+(?P<type>.+?)\s+dengan\s+amplitudo\s+"
    r"(?P<amp>" + _NUM + r")\s*mm",
    re.IGNORECASE,
)


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value.replace(",", "."))
    except ValueError:
        return None


def parse_gempa(deskripsi: Any) -> list[dict[str, Any]]:
    """Turn free-text `gempa.deskripsi` sentences into structured rows.

    The original text is always preserved in `raw`; nothing is substituted.
    """
    if isinstance(deskripsi, str):
        sentences = [deskripsi]
    elif isinstance(deskripsi, list):
        sentences = [str(item) for item in deskripsi]
    else:
        return []

    results: list[dict[str, Any]] = []
    for sentence in sentences:
        match = _EQ_RE.search(sentence)
        if match:
            results.append(
                {
                    "count": int(match.group("count")),
                    "type": match.group("type").strip(),
                    "amplitudeMm": [
                        _to_float(match.group("amp_min")),
                        _to_float(match.group("amp_max")),
                    ],
                    "dominantMm": _to_float(match.group("dominant")),
                    "durationSeconds": [
                        _to_float(match.group("dur_min")),
                        _to_float(match.group("dur_max")),
                    ],
                    "raw": sentence.strip(),
                }
            )
            continue
        single = _SINGLE_RE.search(sentence)
        if single:
            results.append(
                {
                    "count": int(single.group("count")),
                    "type": single.group("type").strip(),
                    "amplitudeMm": [_to_float(single.group("amp")), None],
                    "dominantMm": None,
                    "durationSeconds": [None, None],
                    "raw": sentence.strip(),
                }
            )
    return results


def parse_laporan(laporan: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(laporan, dict):
        return {"gempaParsed": [], "rekomendasiLength": 0}
    gempa = laporan.get("gempa") or {}
    rekomendasi = laporan.get("rekomendasi") or ""
    return {
        "gempaParsed": parse_gempa(gempa.get("deskripsi")),
        "rekomendasiLength": len(rekomendasi) if isinstance(rekomendasi, str) else 0,
        "noticenumber": laporan.get("noticenumber"),
        "tanggal": laporan.get("tanggal"),
    }
