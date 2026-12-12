from __future__ import annotations

import re

# Kategori sederhana (P2/Q2) - berbasis aturan kata kunci pada teks rekomendasi PVMBG.
# Catatan: ini informasi turunan Lensa, bukan penilaian bahaya/resmi.

RULES: list[tuple[str, list[str]]] = [
    ("radius", [r"\bradius\b", r"\bkm\b", r"\bjarak\b", r"\bkawasan\b", r"\bsektor\b"]),
    ("evakuasi", [r"\bevaku", r"\bmengungsi\b", r"\bkosongkan\b"]),
    ("larangan_pendakian", [r"\bpendak", r"\bpuncak\b", r"\bkawah\b"]),
    ("masker_debu", [r"\bmasker\b", r"\bdebu\b", r"\babu\b", r"\brespir"]),
    ("lindungi_air", [r"\bair bersih\b", r"\bhujan abu\b", r"\btertutup\b"]),
    ("awas_lahar", [r"\blahar\b", r"\bhujan\b", r"\bsungai\b", r"\blembah\b"]),
    ("waspada_aliran_piroklastik", [r"\bawan panas\b", r"\bpiroklastik\b"]),
    ("ikuti_pembaruan", [r"\bpembaruan\b", r"\binformasi\b", r"\bmagm", r"\bvona\b"]),
]


def categorize_recommendation(text: str | None) -> list[dict[str, str]]:
    if not text:
        return []
    t = text.lower()
    out = []
    for kategori, patterns in RULES:
        for pat in patterns:
            if re.search(pat, t):
                out.append({"kategori": kategori, "aturan": pat})
                break
    return out
