from __future__ import annotations

import difflib
import re
from typing import Any

from .rekomendasi import extract_structured

_RADIUS_RE = re.compile(r"radius\s+([0-9]+(?:[.,][0-9]+)?)\s*(km|kilometer|meter|m)\b", re.I)
_DISTANCE_RE = re.compile(r"jarak\s+([0-9]+(?:[.,][0-9]+)?)\s*(km|kilometer|meter|m)\b", re.I)
_KM_RE = re.compile(r"([0-9]+(?:[.,][0-9]+)?)\s*km\b", re.I)


def _num(value: str) -> float:
    return float(value.replace(",", "."))


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def extract_fields(text: str | None) -> dict[str, Any]:
    """Extract a few safe, non-interpretive fields from recommendation text.

    These are derived signals for Lensa and are always labelled as derived;
    the verbatim recommendation is kept separately.
    """
    if not text:
        return {
            "charLength": 0,
            "sentences": 0,
            "radiiKm": [],
            "distancesKm": [],
            "mentions": {},
        }

    radii = sorted({_num(m.group(1)) for m in _RADIUS_RE.finditer(text)})
    distances = sorted({_num(m.group(1)) for m in _DISTANCE_RE.finditer(text)})
    keywords = {
        "kawah": len(re.findall(r"\bkawah\b", text, re.I)),
        "sungai": len(re.findall(r"\bsungai\b", text, re.I)),
        "lereng": len(re.findall(r"\blereng\b", text, re.I)),
        "radius": len(re.findall(r"\bradius\b", text, re.I)),
        "masyarakat": len(re.findall(r"\bmasyarakat\b", text, re.I)),
        "wisatawan": len(re.findall(r"\bwisatawan\b", text, re.I)),
        "pendaki": len(re.findall(r"\bpendaki\b", text, re.I)),
        "rekomendasi": len(re.findall(r"\brekomendasi\b", text, re.I)),
    }
    sentences = _sentences(text)
    return {
        "charLength": len(text),
        "sentences": len(sentences),
        "radiiKm": radii,
        "distancesKm": distances,
        "mentions": {k: v for k, v in keywords.items() if v},
    }


def _diff(previous: str, current: str) -> dict[str, Any]:
    prev_sentences = _sentences(previous)
    cur_sentences = _sentences(current)
    matcher = difflib.SequenceMatcher(a=prev_sentences, b=cur_sentences)
    added = [cur_sentences[j] for tag, _i1, _i2, j1, j2 in matcher.get_opcodes()
             if tag in ("insert", "replace") for j in range(j1, j2)]
    removed = [prev_sentences[i] for tag, i1, i2, _j1, _j2 in matcher.get_opcodes()
               if tag in ("delete", "replace") for i in range(i1, i2)]
    similarity = round(matcher.ratio(), 4)
    return {
        "changed": previous.strip() != current.strip(),
        "similarity": similarity,
        "addedSentences": added,
        "removedSentences": removed,
    }


def build_jejak(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Build recommendation versions + diffs from VAR report items."""
    versions: list[dict[str, Any]] = []
    for item in items:
        laporan = (item or {}).get("laporan_terakhir") or {}
        text = laporan.get("rekomendasi") or ""
        if not isinstance(text, str) or not text.strip():
            continue
        gunung = (item or {}).get("gunung_api") or {}
        versions.append(
            {
                "noticenumber": laporan.get("noticenumber"),
                "tanggal": laporan.get("tanggal"),
                "volcanoCode": gunung.get("code"),
                "volcanoName": gunung.get("nama"),
                "rekomendasi": text,
                "fields": extract_fields(text),
                # jarak_km/sektor/sungai/sasaran (Panduan §3 Aha 1); gagal-tertutup.
                "terstruktur": extract_structured(text),
            }
        )

    versions.sort(
        key=lambda v: (str(v.get("tanggal") or ""), str(v.get("noticenumber") or ""))
    )

    previous_text: str | None = None
    for version in versions:
        if previous_text is None:
            version["diff"] = {
                "changed": False,
                "similarity": 1.0,
                "addedSentences": [],
                "removedSentences": [],
            }
        else:
            version["diff"] = _diff(previous_text, version["rekomendasi"])
        previous_text = version["rekomendasi"]

    latest = versions[-1] if versions else None
    for version in versions:
        version["isCurrent"] = version is latest

    changed = sum(1 for v in versions if v["diff"]["changed"])
    return {
        "versions": list(reversed(versions)),
        "summary": {
            "total": len(versions),
            "changedVersions": changed,
            "latestNoticenumber": versions[-1]["noticenumber"] if versions else None,
            "latestTanggal": versions[-1]["tanggal"] if versions else None,
        },
    }
