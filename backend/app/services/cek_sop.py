"""Cek SOP: rekomendasi yang berlaku pada tanggal SOP dan perubahan sejak itu.

Sumber: arsip versi rekomendasi (tabel rekomendasi_versi milik modul data-science).
Tiap baris adalah satu segmen laporan berurutan dengan teks rekomendasi yang sama,
lengkap dengan tanggal mulai dan tanggal terakhirnya. Tidak memanggil API MAGMA.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .. import config


_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
          "September", "Oktober", "November", "Desember")


def _tgl_id(iso: str | None) -> str:
    """'2026-12-12' -> '12 Desember 2026'; nilai lain dikembalikan apa adanya."""
    try:
        y, m, d = str(iso)[:10].split("-")
        return f"{int(d)} {_BULAN[int(m) - 1]} {y}"
    except (ValueError, IndexError):
        return str(iso)


class RiwayatTidakAda(Exception):
    pass


def _baris(kode: str) -> list[dict[str, Any]]:
    path = Path(config.VERSI_DB_PATH)
    if not path.exists():
        raise RiwayatTidakAda("Arsip versi rekomendasi belum tersedia di server ini.")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            "SELECT versi_ke, hash, sama_dengan_versi, teks_verbatim, mulai_noticenumber, "
            "mulai_tanggal, terakhir_noticenumber, terakhir_tanggal, jumlah_laporan, "
            "share_url, entitas_json, celah_arsip_sebelum, fetched_at "
            # Urut menurut tanggal mulai: nomor versi_ke di arsip tidak selalu kronologis.
            "FROM rekomendasi_versi WHERE code = ? ORDER BY mulai_tanggal, mulai_noticenumber, versi_ke",
            (kode.upper(),),
        ).fetchall()
    except sqlite3.Error as exc:
        raise RiwayatTidakAda("Arsip versi rekomendasi tidak bisa dibaca.") from exc
    finally:
        con.close()
    if not rows:
        raise RiwayatTidakAda("Belum ada riwayat versi rekomendasi untuk gunung ini.")
    return [dict(r) for r in rows]


def daftar_arsip() -> list[dict[str, Any]]:
    """Gunung yang punya arsip versi, beserta rentang tanggalnya."""
    path = Path(config.VERSI_DB_PATH)
    if not path.exists():
        return []
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT code, MIN(mulai_tanggal), MAX(terakhir_tanggal), COUNT(*) "
            "FROM rekomendasi_versi GROUP BY code ORDER BY code"
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        con.close()
    return [{"kode": c, "mulai": a, "sampai": b, "jumlah_versi": n} for c, a, b, n in rows]


def _versi(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "versi_ke": row["versi_ke"],
        "teks": row["teks_verbatim"],
        "mulai_tanggal": row["mulai_tanggal"],
        "mulai_noticenumber": row["mulai_noticenumber"],
        "terakhir_tanggal": row["terakhir_tanggal"],
        "terakhir_noticenumber": row["terakhir_noticenumber"],
        "jumlah_laporan": row["jumlah_laporan"],
        "sama_dengan_versi": row["sama_dengan_versi"],
        "url_sumber": row["share_url"],
    }


def _token(teks: str) -> list[str]:
    # Baris baru disimpan sebagai token agar butir bernomor tetap terpisah saat ditampilkan.
    return re.findall(r"\n|\S+", (teks or "").replace("\r\n", "\n"))


def diff_kata(lama: str, baru: str) -> list[dict[str, str]]:
    a, b = _token(lama), _token(baru)
    ops: list[dict[str, str]] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag == "equal":
            ops.append({"op": "sama", "teks": " ".join(a[i1:i2])})
            continue
        if tag in ("delete", "replace"):
            ops.append({"op": "hapus", "teks": " ".join(a[i1:i2])})
        if tag in ("insert", "replace"):
            ops.append({"op": "tambah", "teks": " ".join(b[j1:j2])})
    return ops


def cek_sop(kode: str, tanggal: dt.date) -> dict[str, Any]:
    rows = _baris(kode)
    t = tanggal.isoformat()
    arsip_mulai = rows[0]["mulai_tanggal"]
    arsip_sampai = max(r["terakhir_tanggal"] or "" for r in rows)

    idx = None
    for i, r in enumerate(rows):
        if (r["mulai_tanggal"] or "") <= t:
            idx = i
    terkini = rows[-1]

    hasil: dict[str, Any] = {
        "kode": kode.upper(),
        "tanggal_sop": t,
        "arsip": {"mulai": arsip_mulai, "sampai": arsip_sampai, "jumlah_versi": len(rows)},
        "terkini": _versi(terkini),
        "berlaku_saat_sop": None,
        "catatan_arsip": None,
        "jumlah_perubahan": None,
        "perubahan_terakhir": None,
        "perubahan": [],
        "diff": [],
        "teks_sama_dengan_terkini": None,
        "jarak_terkini": [],
    }

    try:
        hasil["jarak_terkini"] = list((json.loads(terkini["entitas_json"] or "{}") or {}).get("jarak") or [])
    except ValueError:
        hasil["jarak_terkini"] = []

    if t > arsip_sampai:
        hasil["catatan_arsip"] = (
            f"Arsip Lensa untuk gunung ini tercatat sampai {_tgl_id(arsip_sampai)}, sebelum tanggal SOP "
            "Anda. Perubahan sesudahnya belum tercatat; cek laporan terbaru di MAGMA."
        )
    if idx is None:
        hasil["catatan_arsip"] = (
            f"Arsip Lensa untuk gunung ini baru dimulai {_tgl_id(arsip_mulai)}, "
            "jadi rekomendasi yang berlaku pada tanggal SOP tidak tercatat."
        )
        hasil["_fetched_at"] = terkini["fetched_at"]
        return hasil
    else:
        berlaku = rows[idx]
        hasil["berlaku_saat_sop"] = _versi(berlaku)
        nxt = rows[idx + 1] if idx + 1 < len(rows) else None
        if (berlaku["terakhir_tanggal"] or "") < t and nxt is not None and nxt["celah_arsip_sebelum"]:
            hasil["catatan_arsip"] = (
                f"Arsip memiliki celah antara {berlaku['terakhir_tanggal']} dan {nxt['mulai_tanggal']}. "
                f"Yang ditampilkan adalah versi terakhir yang tercatat sebelum tanggal SOP."
            )
        sejak = rows[idx + 1 :]
        hasil["diff"] = diff_kata(berlaku["teks_verbatim"], terkini["teks_verbatim"])
        # Ringkasan untuk warga/pengelola: jarak, arah, sungai, sasaran yang berubah (informasi turunan).
        from .rekomendasi import extract_structured
        from .riwayat import ringkasan_ubah

        hasil["ringkasan_ubah"] = ringkasan_ubah(
            extract_structured(berlaku["teks_verbatim"]), extract_structured(terkini["teks_verbatim"])
        )
        hasil["teks_sama_dengan_terkini"] = berlaku["hash"] == terkini["hash"]

    hasil["jumlah_perubahan"] = len(sejak)
    hasil["perubahan"] = [
        {
            "versi_ke": r["versi_ke"],
            "mulai_tanggal": r["mulai_tanggal"],
            "mulai_noticenumber": r["mulai_noticenumber"],
            "sama_dengan_versi": r["sama_dengan_versi"],
            "url_sumber": r["share_url"],
        }
        for r in sejak
    ]
    hasil["perubahan_terakhir"] = sejak[-1]["mulai_tanggal"] if sejak else None
    hasil["_fetched_at"] = terkini["fetched_at"]
    return hasil
