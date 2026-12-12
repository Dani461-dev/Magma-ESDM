from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from .. import db

RELOCATION_KEYWORDS = (
    "lahan relokasi",
    "calon lahan",
    "huntap",
    "rumah tetap",
    "relokasi",
    "tempat relokasi",
    "lahan hunian tetap",
)

CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("relokasi", ("relokasi", "huntap", "rumah tetap", "dipindahkan")),
    (
        "larangan/pembatasan membangun",
        ("tidak boleh membangun", "larangan membangun", "zona larangan", "tidak untuk permukiman"),
    ),
    ("drainase dan air", ("drainase", "saluran air", "genangan", "air hujan", "pengairan")),
    (
        "penataan/perkuatan lereng",
        ("lereng", "talud", "dinding penahan", "perkuatan", "terasering", "gawir"),
    ),
    ("vegetasi", ("vegetasi", "penanaman", "pohon", "penghijauan")),
    ("pemantauan saat hujan", ("pemantauan", "hujan", "pantau", "waspada hujan")),
    ("sosialisasi dan rambu", ("sosialisasi", "rambu", "papan", "peringatan", "edukasi")),
    ("kajian lanjutan", ("kajian lanjutan", "penyelidikan", "studi", "pemetaan", "pemeriksaan")),
    (
        "penanganan darurat/infrastruktur",
        ("darurat", "perbaikan", "infrastruktur", "jalan", "jembatan"),
    ),
    ("kelayakan lahan relokasi", ("kelayakan lahan", "calon lahan", "lahan relokasi")),
]

_STOPWORDS = {
    "dan", "yang", "di", "ke", "dari", "untuk", "pada", "dengan", "atau", "ini",
    "itu", "adalah", "akan", "tidak", "dalam", "oleh", "juga", "agar", "dapat",
    "sebagai", "karena", "tersebut", "serta", "para", "bagi", "saat", "atas",
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return round(2 * radius * math.asin(math.sqrt(a)), 3)


def is_relocation(title: str | None, description: str | None = None) -> bool:
    haystack = f"{title or ''} {description or ''}".lower()
    return any(keyword in haystack for keyword in RELOCATION_KEYWORDS)


def categorize(text: str | None) -> list[str]:
    haystack = (text or "").lower()
    if not haystack:
        return []
    return [
        category
        for category, keywords in CATEGORY_RULES
        if any(keyword in haystack for keyword in keywords)
    ]


def kajian_sekitar(
    lat: float, lon: float, radius_km: float, limit: int = 50
) -> list[dict[str, Any]]:
    rows = db.list_kajian()
    results: list[dict[str, Any]] = []
    for row in rows:
        item_lat, item_lon = row.get("lat"), row.get("lon")
        if item_lat is None or item_lon is None:
            continue
        distance = haversine_km(lat, lon, float(item_lat), float(item_lon))
        if distance > radius_km:
            continue
        results.append(
            {
                "id": row.get("id"),
                "judul": row.get("judul"),
                "tanggal": row.get("local_datetime") or row.get("tanggal"),
                "jarak_km": distance,
                "lat": item_lat,
                "lon": item_lon,
                "provinsi": row.get("provinsi"),
                "kabupaten": row.get("kabupaten"),
                "kecamatan": row.get("kecamatan"),
                "deskripsi": row.get("deskripsi"),
                "kerentanan": row.get("kerentanan"),
                "rekomendasi": row.get("rekomendasi"),
                "url": row.get("url"),
                "is_relokasi": bool(row.get("is_relokasi")),
                "kategori": categorize(row.get("rekomendasi") or row.get("judul")),
            }
        )
    results.sort(key=lambda item: item["jarak_km"])
    return results[:limit]


def category_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()
    for row in rows:
        for category in categorize(row.get("rekomendasi") or row.get("judul")):
            counter[category] += 1
    total = len(rows)
    return [
        {"kategori": category, "jumlah": count, "dari": total}
        for category, count in counter.most_common()
    ]


def _tokens(text: str | None) -> Counter[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return Counter(word for word in words if len(word) > 2 and word not in _STOPWORDS)


def _cosine(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    numerator = sum(a[word] * b[word] for word in common)
    norm_a = math.sqrt(sum(value * value for value in a.values()))
    norm_b = math.sqrt(sum(value * value for value in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return round(numerator / (norm_a * norm_b), 4)


def _document(row: dict[str, Any]) -> str:
    return " ".join(
        str(row.get(key) or "")
        for key in ("judul", "deskripsi", "kerentanan", "rekomendasi")
    )


def similar_kajian(kajian_id: str, top_n: int = 3) -> list[dict[str, Any]]:
    rows = db.list_kajian()
    target = next((row for row in rows if row.get("id") == kajian_id), None)
    if target is None:
        return []
    target_tokens = _tokens(_document(target))
    scored: list[tuple[float, dict[str, Any]]] = []
    for row in rows:
        if row.get("id") == kajian_id:
            continue
        score = _cosine(target_tokens, _tokens(_document(row)))
        if score <= 0:
            continue
        scored.append((score, row))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "id": row.get("id"),
            "judul": row.get("judul"),
            "tanggal": row.get("local_datetime") or row.get("tanggal"),
            "provinsi": row.get("provinsi"),
            "kabupaten": row.get("kabupaten"),
            "rekomendasi": row.get("rekomendasi"),
            "url": row.get("url"),
            "skor": score,
        }
        for score, row in scored[:top_n]
    ]
