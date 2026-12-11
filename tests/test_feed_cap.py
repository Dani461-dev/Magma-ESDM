import sqlite3
from pathlib import Path

import pytest

from lensa import feed_cap as fc

FIX = Path(__file__).parent / "fixtures"
FEED = (FIX / "cap_feed.xml").read_text(encoding="utf-8")
VEN = (FIX / "cap_ven.xml").read_text(encoding="utf-8")
VONA = (FIX / "cap_vona.xml").read_text(encoding="utf-8")


def test_parse_feed():
    es = fc.parse_feed(FEED)
    assert es and {e.jenis for e in es} <= {"ven", "vona", "lain"}
    ven = next(e for e in es if e.jenis == "ven")
    assert ven.ref == "c6de966c-71fc-463b-92f2-2845bd72d437"
    assert ven.link.startswith("https://vsi.esdm.go.id/data/api/public/cap/ven/")


def test_parse_cap_ven_polygon_ditukar_ke_lonlat():
    a = fc.parse_cap(VEN)
    assert a.status == "Actual" and a.headline.startswith("Semeru")
    assert a.instruction.startswith("Rekomendasi\n1. Tidak melakukan aktivitas")
    assert a.parameter["alert_level"] == "Level III (Siaga)"
    lon, lat = a.polygon_lonlat[0][0]
    assert 112 < lon < 113 and -9 < lat < -8      # sudah (lon, lat), bukan (lat, lon)
    assert a.polygon_lonlat[0][0] == a.polygon_lonlat[0][-1]  # poligon tertutup


def test_hanya_ven_actual_yang_dikirim():
    ven, vona = fc.parse_cap(VEN), fc.parse_cap(VONA)
    e_ven = fc.EntriFeed("urn:magma:ven:x", "ven", "x", "", "", "", "")
    e_vona = fc.EntriFeed("urn:magma:vona:y", "vona", "y", "", "", "", "")
    assert fc.layak_dikirim(e_ven, ven) == (True, "ok")
    assert fc.layak_dikirim(e_vona, vona)[0] is False
    ven.status = "Exercise"
    assert fc.layak_dikirim(e_ven, ven)[0] is False


def test_pesan_verbatim_dan_atribusi():
    a = fc.parse_cap(VEN)
    p = fc.pesan_notifikasi(a)
    assert p["judul"] == a.headline
    assert a.instruction.strip() in p["isi"]
    assert fc.ATRIBUSI in p["isi"] and a.web in p["isi"]


def test_topik():
    assert fc.topik_untuk(fc.parse_cap(VEN)) == "lensa-lumajang"
    a = fc.parse_cap(VEN)
    a.headline = "Ili Lewotolok — Volcanic Eruption — Level II (Waspada)"
    assert fc.topik_untuk(a) == "lensa-ili-lewotolok"


class GatewayPalsu:
    def __init__(self, feed):
        self.con = sqlite3.connect(":memory:")
        self.feed = feed
        self.dipanggil = []

    def get(self, path, params=None, *, auth=True, use_cache=True):
        self.dipanggil.append(path)
        if path.endswith("/feed"):
            return 200, self.feed
        return 200, VEN


def test_jalankan_pertama_tidak_mengirim(monkeypatch):
    terkirim = []
    monkeypatch.setattr(fc, "kirim_ntfy", lambda t, p: terkirim.append(t) or "dry-run")
    gw = GatewayPalsu(FEED)
    hasil = fc.cek_sekali(gw)
    assert hasil and all(not h["dikirim"] for h in hasil)
    assert terkirim == []
    # jalankan kedua tanpa entri baru: tidak ada yang dikirim
    assert fc.cek_sekali(gw) == []


def test_entri_ven_baru_dikirim_sekali(monkeypatch):
    terkirim = []
    monkeypatch.setattr(fc, "kirim_ntfy", lambda t, p: terkirim.append((t, p["judul"])) or "dry-run")
    gw = GatewayPalsu(FEED)
    fc.cek_sekali(gw)                                   # benih
    entri_baru = ("<entry><id>urn:magma:ven:baru-1</id><title>Semeru</title>"
                  "<updated>2026-12-12T00:00:00+07:00</updated></entry>")
    gw.feed = FEED.replace("<entry>", entri_baru.replace("<entry>", "<entry>", 1) + "<entry>", 1)
    hasil = fc.cek_sekali(gw)
    assert [h["id"] for h in hasil] == ["urn:magma:ven:baru-1"]
    assert terkirim == [("lensa-lumajang", fc.parse_cap(VEN).headline)]
    assert fc.cek_sekali(gw) == []                      # tidak dikirim dua kali


def test_xml_berbahaya_ditolak():
    bom = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><feed>&a;</feed>'
    with pytest.raises(Exception):
        fc.parse_feed(bom)
