from __future__ import annotations

import difflib
import hashlib
import re
from typing import Any

DEFAULT_GUNUNG = "SMR"

_DIRECTIONS = [
    ("barat daya", "barat daya"),
    ("barat laut", "barat laut"),
    ("tenggara", "tenggara"),
    ("timur laut", "timur laut"),
    ("baratdaya", "barat daya"),
    ("baratlaut", "barat laut"),
    ("timurlaut", "timur laut"),
    ("utara", "utara"),
    ("timur", "timur"),
    ("selatan", "selatan"),
    ("barat", "barat"),
]

_SASARAN = [
    "masyarakat",
    "wisatawan",
    "pendaki",
    "pengunjung",
    "warga",
    "nelayan",
    "petani",
    "petugas",
    "relawan",
]

_DISTANCE_RE = re.compile(
    r"\b(radius|jarak|sejauh)\s*([0-9]+(?:[.,][0-9]+)?)\s*(km|kilometer|m|meter)\b",
    re.I,
)
_SEKTORAL_RE = re.compile(
    r"\b([0-9]+(?:[.,][0-9]+)?)\s*(km|kilometer)\s+(?:ke\s+arah|arah|sektor)\s+([a-z ]+?)\b",
    re.I,
)
_RIVER_RE = re.compile(
    r"(?:sepanjang|aliran|sungai|kali|besuk)\s+"
    r"((?:[A-Z][A-Za-z0-9-]+)(?:\s+[A-Z][A-Za-z0-9-]+){0,3})"
)


def _num(value: str) -> float:
    return float(value.replace(",", "."))


def _km(value: str, unit: str) -> float:
    number = _num(value)
    return round(number / 1000, 3) if unit.lower() in ("m", "meter") else round(number, 3)


def normalize_text(text: str) -> str:
    lines = []
    for raw in str(text or "").splitlines():
        line = re.sub(r"^\s*(?:\d+[.)]|[-•*])\s*", "", raw.strip())
        if line:
            lines.append(line)
    joined = " ".join(lines)
    joined = joined.replace("\u2013", "-").replace("\u2014", "-")
    joined = re.sub(r"\s+", " ", joined).strip()
    return joined


def hash_text(normalized: str) -> str:
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:32]


def _peran_jarak(sebelum: str) -> str:
    """Apa arti angka jarak itu menurut kalimat PVMBG di depannya: 'larangan' (tidak beraktivitas di dalam radius)
    atau 'jangkauan' (potensi bahaya menjangkau jarak itu). Kosong kalau tidak jelas."""
    t = re.sub(r"\s+", " ", sebelum).lower()
    # Kalimat terakhir saja, supaya kalimat sebelumnya tidak ikut menentukan.
    t = re.split(r"[.;]\s", t)[-1]
    if re.search(r"menjangkau|terlanda|jangkauan|hingga jarak|sejauh maksimal|berpotensi", t):
        return "jangkauan"
    if re.search(r"tidak\s*(?:diperbolehkan|boleh|mem?asuki|mendekati|me?lakukan|beraktivitas|berada|mendaki)|dilarang|menjauhi", t):
        return "larangan"
    return ""


def _keterangan_jarak(sisa: str) -> str:
    """Frasa 'dari ...' tepat setelah angka jarak, mis. 'dari pusat erupsi Anak Krakatau'. Kosong kalau tidak ada."""
    m = re.match(r"\s*(dari\s+[^,.;:()\n]{3,80})", sisa, re.I)
    if not m:
        return ""
    frasa = re.split(r"\s+(?:dan|serta|yang|di|ke|agar|untuk|sejauh|radius|karena|sebab|akibat|terhadap|bila|apabila|jika)\s+", m.group(1) + " ", maxsplit=1)[0].strip()
    # Potong di batas kata, tanpa kata tergantung di ujung.
    return re.sub(r"\s+(?:dan|serta|yang|di|ke|dari)$", "", frasa)


def extract_structured(text: str) -> dict[str, Any]:
    """Extract conservative structured fields. Uncertain values stay empty."""
    if not text:
        return {
            "jarak_km": [],
            "sektor": [],
            "sungai": [],
            "sasaran": [],
        }

    distances: list[dict[str, Any]] = []
    seen: set[tuple[str, float, str]] = set()
    for match in _DISTANCE_RE.finditer(text):
        kind, value, unit = match.group(1).lower(), match.group(2), match.group(3)
        km = _km(value, unit)
        key = (kind, km, unit.lower())
        if key in seen:
            continue
        seen.add(key)
        start = max(0, match.start() - 25)
        end = min(len(text), match.end() + 25)
        distances.append(
            {"km": km, "jenis": kind, "konteks": text[start:end].strip(), "keterangan": _keterangan_jarak(text[match.end():]), "peran": _peran_jarak(text[max(0, match.start() - 90):match.start()])}
        )

    for match in _SEKTORAL_RE.finditer(text):
        km = _km(match.group(1), match.group(2))
        mention = match.group(3).strip().lower()
        sektor = next((canon for key, canon in _DIRECTIONS if key in mention), None)
        if sektor is None:
            continue
        distances.append(
            {
                "km": km,
                "jenis": "sektoral",
                "sektor": sektor,
                "konteks": match.group(0).strip(),
            }
        )

    sector_text = text.lower()
    sectors = [
        canon
        for key, canon in _DIRECTIONS
        if re.search(r"\b" + re.escape(key) + r"\b", sector_text)
    ]
    # de-duplicate while preserving canonical order
    sectors = list(dict.fromkeys(sectors))

    rivers = list(dict.fromkeys(match.group(1).strip() for match in _RIVER_RE.finditer(text)))

    sasaran = [
        word for word in _SASARAN if re.search(r"\b" + word + r"\b", text, re.I)
    ]

    return {
        "jarak_km": distances,
        "sektor": sectors,
        "sungai": rivers,
        "sasaran": sasaran,
    }


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", (text or "").strip())
    return [part.strip() for part in parts if part.strip()]


def diff_text(previous: str, current: str) -> dict[str, Any]:
    prev_sentences = _sentences(previous)
    cur_sentences = _sentences(current)
    matcher = difflib.SequenceMatcher(a=prev_sentences, b=cur_sentences)
    added = [
        cur_sentences[j]
        for tag, _i1, _i2, j1, j2 in matcher.get_opcodes()
        if tag in ("insert", "replace")
        for j in range(j1, j2)
    ]
    removed = [
        prev_sentences[i]
        for tag, i1, i2, _j1, _j2 in matcher.get_opcodes()
        if tag in ("delete", "replace")
        for i in range(i1, i2)
    ]
    return {
        "berubah": previous.strip() != current.strip(),
        "kemiripan": round(matcher.ratio(), 4),
        "ditambahkan": added,
        "dihapus": removed,
    }


def build_versions(items: list[dict[str, Any]], fallback_code: str = "") -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for item in items:
        report = (item or {}).get("laporan_terakhir") or {}
        text = report.get("rekomendasi") or ""
        if not isinstance(text, str) or not text.strip():
            continue
        volcano = (item or {}).get("gunung_api") or {}
        records.append(
            {
                "kode": volcano.get("code") or fallback_code,
                "nama": volcano.get("nama"),
                "noticenumber": report.get("noticenumber"),
                "tanggal": report.get("tanggal"),
                "teks": text,
            }
        )

    records.sort(key=lambda r: (str(r.get("tanggal") or ""), str(r.get("noticenumber") or "")))

    grouped: dict[str, dict[str, Any]] = {}
    for record in records:
        normalized = normalize_text(record["teks"])
        if not normalized:
            continue
        digest = hash_text(normalized)
        if digest not in grouped:
            grouped[digest] = {
                "hash": digest,
                "kode": record["kode"],
                "nama": record["nama"],
                "teks": record["teks"],
                "fields": extract_structured(record["teks"]),
                "pertama": record,
                "terakhir": record,
                "jumlah_laporan": 0,
            }
        entry = grouped[digest]
        entry["terakhir"] = record
        entry["jumlah_laporan"] += 1

    unique = sorted(
        grouped.values(),
        key=lambda g: (str(g["terakhir"].get("tanggal") or ""), str(g["terakhir"].get("noticenumber") or "")),
    )

    versions: list[dict[str, Any]] = []
    previous_text: str | None = None
    for entry in unique:
        diff = (
            diff_text(previous_text, entry["teks"])
            if previous_text is not None
            else {"berubah": False, "kemiripan": 1.0, "ditambahkan": [], "dihapus": []}
        )
        version = {
            "kode": entry["kode"],
            "nama": entry["nama"],
            "hash": entry["hash"],
            "noticenumber": entry["terakhir"].get("noticenumber"),
            "tanggal": entry["terakhir"].get("tanggal"),
            "noticenumber_pertama": entry["pertama"].get("noticenumber"),
            "tanggal_pertama": entry["pertama"].get("tanggal"),
            "jumlah_laporan": entry["jumlah_laporan"],
            "teks": entry["teks"],
            "fields": entry["fields"],
            "diff": diff,
            "terkini": False,
        }
        versions.append(version)
        previous_text = entry["teks"]

    if versions:
        versions[-1]["terkini"] = True
    return versions


def versions_from_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Rebuild display versions from persisted rows (already unique by hash)."""
    versions: list[dict[str, Any]] = []
    previous_text: str | None = None
    for row in rows:
        text = row.get("teks") or ""
        diff = (
            diff_text(previous_text, text)
            if previous_text is not None
            else {"berubah": False, "kemiripan": 1.0, "ditambahkan": [], "dihapus": []}
        )
        fields = row.get("fields")
        if not isinstance(fields, dict):
            fields = extract_structured(text)
        versions.append(
            {
                "kode": row.get("kode"),
                "noticenumber": row.get("noticenumber"),
                "tanggal": row.get("tanggal"),
                "hash": row.get("hash"),
                "jumlah_laporan": 1,
                "teks": text,
                "fields": fields,
                "diff": diff,
                "terkini": False,
            }
        )
        previous_text = text
    if versions:
        versions[-1]["terkini"] = True
    return versions


def summary(versions: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "jumlah_versi": len(versions),
        "jumlah_perubahan": sum(1 for v in versions if v["diff"]["berubah"]),
        "terkini_noticenumber": versions[-1]["noticenumber"] if versions else None,
        "terkini_tanggal": versions[-1]["tanggal"] if versions else None,
        "terkini_hash": versions[-1]["hash"] if versions else None,
    }
