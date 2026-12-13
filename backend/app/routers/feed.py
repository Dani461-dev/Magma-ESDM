from __future__ import annotations

from typing import Any
from xml.sax.saxutils import escape, quoteattr

from fastapi import APIRouter
from fastapi.responses import Response

from .. import config, db
from ..normalize import iso
from ..services.recommendation import _diff
from ..services.rekomendasi import hash_text, normalize_text
from ..services.riwayat import kode_arsip, susun_riwayat

router = APIRouter(prefix="/feed", tags=["feed"])


def _updated(tanggal: str | None) -> str:
    if not tanggal:
        return "1970-01-01T00:00:00+07:00"
    if "T" in tanggal:
        return tanggal
    return f"{tanggal}T00:00:00+07:00"


@router.get("/perubahan-rekomendasi.atom")
async def perubahan_atom(kode: str | None = None) -> Response:
    rows = db.all_rekomendasi_versi()
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row.get("kode") or "").upper(), []).append(row)
    codes = sorted(set(grouped) | set(kode_arsip()))
    if kode:
        codes = [c for c in codes if c == kode.upper()]

    # Satu entri setiap kali teks rekomendasi berganti: arsip panjang + versi yang ditarik backend.
    entries: list[dict[str, Any]] = []
    for code in codes:
        laporan = sorted(
            (
                {"rekomendasi": r.get("teks"), "tanggal": r.get("tanggal"), "noticenumber": r.get("noticenumber")}
                for r in grouped.get(code, [])
            ),
            key=lambda r: (str(r.get("tanggal") or ""), str(r.get("noticenumber") or "")),
        )
        masa = susun_riwayat(code, laporan)["masa"]
        sebelum: str | None = None
        for m in masa:
            d = _diff(sebelum, m["teks"]) if sebelum else None
            entries.append(
                {
                    "kode": code,
                    "hash": hash_text(normalize_text(m["teks"]))[:16] + "-" + str(m["mulai_tanggal"]),
                    "tanggal": m["mulai_tanggal"],
                    "noticenumber": m["mulai_noticenumber"],
                    "teks": m["teks"],
                    "diff": {
                        "ditambahkan": d["addedSentences"] if d else [],
                        "dihapus": d["removedSentences"] if d else [],
                    },
                    "nama": None,
                }
            )
            sebelum = m["teks"]

    entries.sort(key=lambda item: _updated(item["tanggal"]), reverse=True)
    entries = entries[:50]
    feed_updated = _updated(entries[0]["tanggal"]) if entries else "1970-01-01T00:00:00+07:00"

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
        "  <id>urn:lensa:feed:perubahan-rekomendasi</id>",
        "  <title>Lensa MAGMA — Perubahan Rekomendasi</title>",
        f"  <updated>{feed_updated}</updated>",
        "  <author><name>Lensa MAGMA</name></author>",
        "  <link rel=\"self\" href="
        + quoteattr(f"{config.PUBLIC_BASE_URL}/feed/perubahan-rekomendasi.atom")
        + "/>",
        "  <subtitle>Informasi turunan Lensa, bukan informasi resmi PVMBG.</subtitle>",
    ]

    for entry in entries:
        code = entry["kode"]
        added = " ".join(entry["diff"].get("ditambahkan") or [])
        removed = " ".join(entry["diff"].get("dihapus") or [])
        summary_text = (
            f"Perubahan rekomendasi {code}. "
            + (f"Ditambahkan: {added} " if added else "")
            + (f"Dihapus: {removed}" if removed else "")
        ).strip()
        link = f"{config.PUBLIC_BASE_URL}/#/app/jejak?code={code}"
        lines.extend(
            [
                "  <entry>",
                f"    <id>urn:lensa:rekomendasi:{escape(code)}:{escape(entry['hash'])}</id>",
                "    <title>"
                + escape(
                    f"Perubahan rekomendasi {entry.get('nama') or code} — {entry['tanggal']} "
                    f"({entry['noticenumber']})"
                )
                + "</title>",
                f"    <updated>{_updated(entry['tanggal'])}</updated>",
                f"    <link href={quoteattr(link)}/>",
                "    <category term=\"informasi-turunan-lensa\"/>",
                f"    <summary>{escape(summary_text)}</summary>",
                "    <content type=\"text\">" + escape(entry["teks"]) + "</content>",
                "  </entry>",
            ]
        )

    lines.append("</feed>")
    return Response(
        content="\n".join(lines),
        media_type="application/atom+xml; charset=utf-8",
        headers={
            "X-Data-Source": config.SOURCE,
            "X-Derived": "true",
        },
    )
