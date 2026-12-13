"""Riwayat versi teks rekomendasi satu gunung api, untuk Jejak dan Lembar Perubahan.

Satu "versi" adalah satu masa ketika teks rekomendasi di laporan VAR sama persis. Laporan harian
yang teksnya tidak berubah tidak dihitung sebagai versi baru.

Sumber utama: arsip versi tim data (tabel `rekomendasi_versi` di data/snapshot.sqlite), yang
menjangkau bertahun-tahun ke belakang. Laporan VAR terbaru dari MAGMA ditambahkan di ujung bila
teksnya belum ada di arsip. Gunung tanpa arsip memakai laporan terbaru saja.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .. import config
from .recommendation import _diff
from .rekomendasi import extract_structured


def _norm(teks: str | None) -> str:
    return re.sub(r"\s+", " ", (teks or "").strip()).lower()


def _loads(nilai: str | None) -> Any:
    if not nilai:
        return None
    try:
        return json.loads(nilai)
    except ValueError:
        return None


def _arsip(kode: str) -> list[dict[str, Any]]:
    path = Path(config.VERSI_DB_PATH)
    if not path.exists():
        return []
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            "SELECT versi_ke, sama_dengan_versi, teks_verbatim, mulai_noticenumber, mulai_tanggal, "
            "terakhir_noticenumber, terakhir_tanggal, jumlah_laporan, share_url, "
            "perubahan_entitas_json, celah_arsip_sebelum "
            "FROM rekomendasi_versi WHERE code = ? "
            "ORDER BY mulai_tanggal, mulai_noticenumber, versi_ke",
            (kode.upper(),),
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        con.close()
    return [
        {
            "teks": r["teks_verbatim"],
            "mulai_tanggal": r["mulai_tanggal"],
            "mulai_noticenumber": r["mulai_noticenumber"],
            "sampai_tanggal": r["terakhir_tanggal"],
            "sampai_noticenumber": r["terakhir_noticenumber"],
            "jumlah_laporan": r["jumlah_laporan"],
            "tautan": r["share_url"],
            "celah_sebelum": bool(r["celah_arsip_sebelum"]),
            "perubahan_isi": _loads(r["perubahan_entitas_json"]),
            "sumber_baris": "arsip",
        }
        for r in rows
        if (r["teks_verbatim"] or "").strip()
    ]


def kode_arsip() -> list[str]:
    """Kode gunung yang punya arsip versi."""
    path = Path(config.VERSI_DB_PATH)
    if not path.exists():
        return []
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        return [r[0] for r in con.execute("SELECT DISTINCT code FROM rekomendasi_versi ORDER BY code")]
    except sqlite3.Error:
        return []
    finally:
        con.close()


def _dari_laporan(laporan: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Laporan VAR (urut waktu) dipadatkan: laporan berturut-turut dengan teks sama jadi satu."""
    hasil: list[dict[str, Any]] = []
    for lap in laporan:
        teks = lap.get("rekomendasi") or ""
        if not teks.strip():
            continue
        tanggal = str(lap.get("tanggal") or "")[:10] or None
        if hasil and _norm(hasil[-1]["teks"]) == _norm(teks):
            hasil[-1]["sampai_tanggal"] = tanggal
            hasil[-1]["sampai_noticenumber"] = lap.get("noticenumber")
            hasil[-1]["jumlah_laporan"] += 1
            continue
        hasil.append(
            {
                "teks": teks,
                "mulai_tanggal": tanggal,
                "mulai_noticenumber": lap.get("noticenumber"),
                "sampai_tanggal": tanggal,
                "sampai_noticenumber": lap.get("noticenumber"),
                "jumlah_laporan": 1,
                "tautan": None,
                "celah_sebelum": False,
                "perubahan_isi": None,
                "sumber_baris": "laporan",
            }
        )
    return hasil


def _angka(km: float) -> str:
    return (f"{km:g}").replace(".", ",") + " km"


def _daftar(items: list[str]) -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " dan " + items[-1]


def ringkasan_ubah(lama: dict[str, Any], baru: dict[str, Any]) -> list[str]:
    """Kalimat pendek untuk warga: jarak, arah, sungai, dan sasaran yang berubah.

    Dibaca otomatis dari kedua teks (informasi turunan). Kosong kalau tidak ada yang terbaca berubah.
    """
    out: list[str] = []
    # Tiap arti angka (larangan beraktivitas / jangkauan bahaya / tidak jelas) dibandingkan sendiri-sendiri,
    # supaya "radius larangan" tidak tercampur dengan "jangkauan awan panas".
    judul_peran = {"larangan": "Radius larangan beraktivitas warga", "jangkauan": "Jangkauan bahaya"}

    def _per_peran(sumber: dict[str, Any], peran: str) -> dict[float, dict[str, Any]]:
        hasil: dict[float, dict[str, Any]] = {}
        for j in sumber.get("jarak_km") or []:
            if j.get("km") is not None and (j.get("peran") or "") == peran:
                hasil.setdefault(float(j["km"]), j)
        return hasil

    for peran in ("larangan", "jangkauan", ""):
        d_lama, d_baru = _per_peran(lama, peran), _per_peran(baru, peran)
        hilang = [k for k in sorted(d_lama) if k not in d_baru]
        muncul = [k for k in sorted(d_baru) if k not in d_lama]
        if not hilang and not muncul:
            continue
        contoh = d_baru[muncul[0]] if muncul else d_lama[hilang[0]]
        judul = judul_peran.get(peran) or ("Radius" if contoh.get("jenis") == "radius" else "Jarak")
        ket = (d_baru[muncul[0]].get("keterangan") if muncul else "") or (d_lama[hilang[0]].get("keterangan") if hilang else "") or ""
        akhir = f" {ket}" if ket else ""
        if hilang and muncul:
            out.append(f"{judul} {_daftar([_angka(k) for k in hilang])} menjadi {_daftar([_angka(k) for k in muncul])}{akhir}")
        elif muncul:
            out.append(f"{judul} baru disebut: {_daftar([_angka(k) for k in muncul])}{akhir}")
        else:
            out.append(f"{judul} {_daftar([_angka(k) for k in hilang])}{akhir} tidak disebut lagi")
    kalimat = {
        "sektor": ("Arah baru disebut: {}", "Arah {} tidak disebut lagi"),
        "sungai": ("Sungai baru disebut: {}", "Sungai {} tidak disebut lagi"),
        "sasaran": ("Kini juga ditujukan untuk {}", "Tidak lagi menyebut {}"),
    }
    for kunci, (pola_tambah, pola_hapus) in kalimat.items():
        a = list(lama.get(kunci) or [])
        b = list(baru.get(kunci) or [])
        tambah = [x for x in b if x not in a]
        hapus = [x for x in a if x not in b]
        if tambah:
            out.append(pola_tambah.format(_daftar(tambah)))
        if hapus:
            out.append(pola_hapus.format(_daftar(hapus)))
    return out


def susun_riwayat(kode: str, laporan_terbaru: list[dict[str, Any]]) -> dict[str, Any]:
    """`laporan_terbaru`: dict dengan rekomendasi/tanggal/noticenumber, urut lama ke baru."""
    arsip = _arsip(kode)
    terbaru = _dari_laporan(laporan_terbaru)
    if arsip:
        versi = list(arsip)
        akhir_arsip = str(arsip[-1].get("sampai_tanggal") or "")
        for seg in terbaru:
            if str(seg.get("sampai_tanggal") or "") <= akhir_arsip:
                continue
            if _norm(seg["teks"]) == _norm(versi[-1]["teks"]):
                # Teks masih sama dengan versi terakhir arsip: perpanjang masa berlakunya.
                versi[-1] = {
                    **versi[-1],
                    "sampai_tanggal": seg["sampai_tanggal"],
                    "sampai_noticenumber": seg["sampai_noticenumber"],
                    "jumlah_laporan": (versi[-1]["jumlah_laporan"] or 0) + seg["jumlah_laporan"],
                }
            else:
                versi.append(seg)
        sumber = "arsip"
    else:
        versi = terbaru
        sumber = "laporan"

    # Teks yang sama bisa muncul lagi setelah diganti (mis. bergantian antar jenis laporan).
    # Satu versi = satu teks unik, diurutkan menurut kemunculan pertamanya.
    grup: dict[str, dict[str, Any]] = {}
    for seg in versi:
        kunci = _norm(seg["teks"])
        g = grup.get(kunci)
        if g is None:
            grup[kunci] = {**seg, "jumlah_masa": 1, "laporan_terakhir": seg.get("sampai_noticenumber")}
            continue
        g["sampai_tanggal"] = seg["sampai_tanggal"]
        g["sampai_noticenumber"] = seg["sampai_noticenumber"]
        g["jumlah_laporan"] = (g["jumlah_laporan"] or 0) + (seg["jumlah_laporan"] or 0)
        g["jumlah_masa"] += 1
    unik = list(grup.values())
    kunci_sekarang = _norm(versi[-1]["teks"]) if versi else None

    sebelumnya: str | None = None
    terstruktur_sebelumnya: dict[str, Any] = {}
    for i, v in enumerate(unik, start=1):
        v["ke"] = i
        v["dipakai_bergantian"] = v["jumlah_masa"] > 1
        v["terstruktur"] = extract_structured(v["teks"])
        if sebelumnya is None:
            v["perubahan"] = None
        else:
            d = _diff(sebelumnya, v["teks"])
            v["perubahan"] = {
                "ditambah": d["addedSentences"],
                "dihapus": d["removedSentences"],
                "kemiripan": d["similarity"],
                "ringkasan": ringkasan_ubah(terstruktur_sebelumnya, v["terstruktur"]),
            }
        sebelumnya = v["teks"]
        terstruktur_sebelumnya = v["terstruktur"]
        v["berlaku_sekarang"] = _norm(v["teks"]) == kunci_sekarang

    def _masa(seg: dict[str, Any] | None) -> dict[str, Any] | None:
        if seg is None:
            return None
        return {k: seg.get(k) for k in ("teks", "mulai_tanggal", "mulai_noticenumber", "sampai_tanggal", "jumlah_laporan")}

    return {
        "sumber": sumber,
        "versi": list(reversed(unik)),
        # Semua masa berurutan (lama ke baru); tiap masa teksnya beda dari masa sebelumnya.
        "masa": [_masa(seg) for seg in versi],
        # Pergantian terakhir yang sebenarnya terjadi (untuk Lembar Perubahan).
        "masa_sekarang": _masa(versi[-1] if versi else None),
        "masa_sebelumnya": _masa(versi[-2] if len(versi) >= 2 else None),
        "ringkasan": {
            "jumlah_versi": len(unik),
            "jumlah_perubahan": max(len(unik) - 1, 0),
            "jumlah_pergantian": max(len(versi) - 1, 0),
            "jumlah_laporan": sum(int(v.get("jumlah_laporan") or 0) for v in versi),
            "dari_tanggal": versi[0]["mulai_tanggal"] if versi else None,
            "sampai_tanggal": versi[-1]["sampai_tanggal"] if versi else None,
            "berlaku_sejak": versi[-1]["mulai_tanggal"] if versi else None,
        },
    }
