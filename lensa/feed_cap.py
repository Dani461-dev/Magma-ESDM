"""Pembaca feed CAP MAGMA (VEN + VONA) dan penyiap notifikasi.

- Feed: GET /api/public/cap/feed (publik, tanpa token; cache publik ~30 detik).
- Entri baru dideteksi dari tabel cap_entry (id unik).
- Hanya VEN (laporan letusan) berstatus CAP 'Actual' yang diteruskan ke notifikasi.
  VONA (untuk penerbangan) disimpan tetapi tidak dikirim.
- Isi notifikasi = headline + instruksi PVMBG apa adanya + tautan MAGMA + atribusi.
  Lensa tidak menulis ulang, tidak menilai, dan tidak menerbitkan ulang CAP.
- Pengiriman ntfy hanya kalau NTFY_URL dan NTFY_TOKEN diset (server self-host dengan
  akses kirim terkunci). Tanpa itu: mode uji coba (dry-run), pesan hanya dicetak.

Pemakaian:
    python -m lensa.feed_cap sekali          # cek feed satu kali
    python -m lensa.feed_cap pantau 60       # cek setiap 60 detik (minimal 30)
"""
from __future__ import annotations

import os
import re
import sqlite3
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import httpx
from defusedxml import ElementTree as ET

from lensa.gateway import Gateway, connect

ATOM = "{http://www.w3.org/2005/Atom}"
CAP = "{urn:oasis:names:tc:emergency:cap:1.2}"
MIN_INTERVAL_S = 30
ATRIBUSI = "Sumber: MAGMA Indonesia, PVMBG. Aplikasi ini bukan kanal peringatan resmi PVMBG."

# Satu topik per kabupaten (panduan §4). Gunung yang tidak terdaftar memakai topik per nama gunung.
TOPIK_NAMA = {"Semeru": "lensa-lumajang", "Guntur": "lensa-garut", "Papandayan": "lensa-garut"}


@dataclass
class EntriFeed:
    id: str
    jenis: str          # 'ven' | 'vona' | 'lain'
    ref: str            # uuid VEN / nomor VONA
    judul: str
    updated: str
    link: str
    ringkasan: str


@dataclass
class CapAlert:
    identifier: str
    status: str
    msg_type: str
    sent: str
    headline: str
    description: str
    instruction: str
    web: str
    area_desc: str
    parameter: dict = field(default_factory=dict)
    polygon_lonlat: list = field(default_factory=list)   # [[(lon, lat), ...], ...]


def parse_feed(xml_text: str) -> list[EntriFeed]:
    root = ET.fromstring(xml_text.encode("utf-8"))
    out = []
    for e in root.findall(f"{ATOM}entry"):
        eid = (e.findtext(f"{ATOM}id") or "").strip()
        m = re.match(r"urn:magma:(ven|vona):(.+)$", eid)
        link = e.find(f"{ATOM}link")
        out.append(EntriFeed(
            id=eid, jenis=m.group(1) if m else "lain", ref=m.group(2) if m else "",
            judul=(e.findtext(f"{ATOM}title") or "").strip(),
            updated=(e.findtext(f"{ATOM}updated") or "").strip(),
            link=link.get("href", "") if link is not None else "",
            ringkasan=(e.findtext(f"{ATOM}summary") or "").strip()))
    return out


def _polygon(teks: str) -> list[tuple[float, float]]:
    """CAP menulis 'lat,lon lat,lon ...'; dikembalikan sebagai (lon, lat) untuk GeoJSON."""
    pts = []
    for pasangan in teks.split():
        lat, lon = pasangan.split(",")
        pts.append((float(lon), float(lat)))
    return pts


def parse_cap(xml_text: str) -> CapAlert:
    root = ET.fromstring(xml_text.encode("utf-8"))
    info = root.find(f"{CAP}info")
    area = info.find(f"{CAP}area") if info is not None else None
    t = lambda node, tag: ((node.findtext(f"{CAP}{tag}") if node is not None else None) or "").strip()
    params = {}
    if info is not None:
        for p in info.findall(f"{CAP}parameter"):
            params[t(p, "valueName")] = t(p, "value")
    polys = [_polygon(p.text) for p in area.findall(f"{CAP}polygon")] if area is not None else []
    return CapAlert(
        identifier=t(root, "identifier"), status=t(root, "status"), msg_type=t(root, "msgType"),
        sent=t(root, "sent"), headline=t(info, "headline"), description=t(info, "description"),
        instruction=(info.findtext(f"{CAP}instruction") or "") if info is not None else "",
        web=t(info, "web"), area_desc=t(area, "areaDesc"), parameter=params, polygon_lonlat=polys)


def _tabel(con: sqlite3.Connection) -> None:
    con.execute("""CREATE TABLE IF NOT EXISTS cap_entry (
        id TEXT PRIMARY KEY, jenis TEXT, ref TEXT, judul TEXT, updated TEXT, link TEXT,
        ringkasan TEXT, first_seen_at TEXT, notifikasi_status TEXT)""")


def simpan_baru(con: sqlite3.Connection, entri: list[EntriFeed]) -> list[EntriFeed]:
    """Simpan entri; kembalikan yang belum pernah terlihat."""
    _tabel(con)
    baru = []
    now = datetime.now(timezone.utc).isoformat()
    for e in entri:
        cur = con.execute("INSERT OR IGNORE INTO cap_entry VALUES (?,?,?,?,?,?,?,?,NULL)",
                          (e.id, e.jenis, e.ref, e.judul, e.updated, e.link, e.ringkasan, now))
        if cur.rowcount:
            baru.append(e)
    con.commit()
    return baru


def topik_untuk(alert: CapAlert) -> str:
    """Nama gunung diambil dari headline CAP ('Semeru — Volcanic Eruption — ...')."""
    nama = alert.headline.split("—")[0].strip()
    if nama in TOPIK_NAMA:
        return TOPIK_NAMA[nama]
    slug = re.sub(r"[^a-z0-9]+", "-", nama.lower()).strip("-")
    return f"lensa-{slug or 'lain'}"


def pesan_notifikasi(alert: CapAlert) -> dict:
    """Judul dan isi notifikasi: hanya kutipan CAP + tautan + atribusi."""
    body = [alert.description.strip()]
    if alert.instruction.strip():
        body += ["", "Yang diminta PVMBG:", alert.instruction.strip()]
    body += ["", f"Waktu terbit: {alert.sent}", alert.web, ATRIBUSI]
    return {"judul": alert.headline, "isi": "\n".join(b for b in body if b is not None), "klik": alert.web}


def layak_dikirim(e: EntriFeed, alert: CapAlert) -> tuple[bool, str]:
    if e.jenis != "ven":
        return False, "bukan VEN"
    if alert.status != "Actual":
        return False, f"status CAP {alert.status!r}, bukan Actual"
    if alert.msg_type not in ("Alert", "Update"):
        return False, f"msgType {alert.msg_type!r}"
    return True, "ok"


def kirim_ntfy(topik: str, pesan: dict) -> str:
    url, token = os.environ.get("NTFY_URL"), os.environ.get("NTFY_TOKEN")
    if not url or not token:
        print(f"[uji coba] topik={topik}\n  {pesan['judul']}\n  " + pesan["isi"].replace("\n", "\n  "))
        return "dry-run"
    r = httpx.post(f"{url.rstrip('/')}/{topik}", content=pesan["isi"].encode("utf-8"), timeout=30,
                   headers={"Authorization": f"Bearer {token}", "Title": pesan["judul"].encode("utf-8"),
                            "Click": pesan["klik"], "Tags": "volcano"})
    return f"HTTP {r.status_code}"


def cek_sekali(gw: Gateway, kirim: bool = True) -> list[dict]:
    status, xml_text = gw.get("/api/public/cap/feed", auth=False, use_cache=False)
    if status != 200 or not isinstance(xml_text, str):
        raise RuntimeError(f"Feed CAP gagal: HTTP {status}")
    _tabel(gw.con)
    pertama_kali = gw.con.execute("SELECT COUNT(*) FROM cap_entry").fetchone()[0] == 0
    baru = simpan_baru(gw.con, parse_feed(xml_text))
    if pertama_kali:
        # Jalankan pertama: entri yang sudah ada di feed adalah arsip, bukan kejadian baru.
        gw.con.execute("UPDATE cap_entry SET notifikasi_status='awal: tidak dikirim'")
        gw.con.commit()
        return [{"id": e.id, "dikirim": False, "alasan": "jalankan pertama"} for e in baru]
    hasil = []
    for e in baru:
        if e.jenis != "ven":
            hasil.append({"id": e.id, "dikirim": False, "alasan": "bukan VEN"})
            continue
        s, cap_xml = gw.get(f"/api/public/cap/ven/{e.ref}", auth=False)
        if s != 200:
            hasil.append({"id": e.id, "dikirim": False, "alasan": f"CAP VEN HTTP {s}"})
            continue
        alert = parse_cap(cap_xml)
        ok, alasan = layak_dikirim(e, alert)
        st = None
        if ok and kirim:
            st = kirim_ntfy(topik_untuk(alert), pesan_notifikasi(alert))
        gw.con.execute("UPDATE cap_entry SET notifikasi_status=? WHERE id=?", (st or alasan, e.id))
        gw.con.commit()
        hasil.append({"id": e.id, "dikirim": bool(st), "alasan": st or alasan})
    return hasil


if __name__ == "__main__":
    gw = Gateway()
    mode = sys.argv[1] if len(sys.argv) > 1 else "sekali"
    if mode == "pantau":
        interval = max(MIN_INTERVAL_S, int(sys.argv[2]) if len(sys.argv) > 2 else 60)
        while True:
            print(datetime.now().isoformat(timespec="seconds"), cek_sekali(gw))
            time.sleep(interval)
    else:
        for h in cek_sekali(gw):
            print(h)
