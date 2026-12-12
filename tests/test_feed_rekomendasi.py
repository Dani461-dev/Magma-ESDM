import re
from datetime import datetime, timedelta, timezone

from defusedxml import ElementTree as DET

from lensa import feed_rekomendasi as fr

SEKARANG = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
NS = {"a": "http://www.w3.org/2005/Atom"}
TERLARANG = ["prediksi", "aman", "berbahaya", "meningkat", "menurun", "tinggi", "normal", "waspada",
             "siaga", "awas", "tidak biasa", "rawan", "berisiko", "stabil", "peringatan dini"]
V1 = ("1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 20 km "
      "dari puncak. 2. Tidak beraktivitas dalam radius 8 Km dari kawah/puncak Gunung Api Semeru.")
V2 = ("1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km "
      "dari puncak. 2. Tidak beraktivitas dalam radius 5 Km dari kawah/puncak Gunung Api Semeru. "
      "<script>x</script> & lainnya")


def _unik(*teks):
    return [{"urutan": i, "teks_verbatim": t, "pertama_tanggal": f"2026-0{i}-01",
             "terakhir_tanggal": f"2026-0{i}-28", "jumlah_laporan": 4, "berganti_ganti": False,
             "celah_arsip_sebelum": False, "share_url": f"https://magma/x{i}"}
            for i, t in enumerate(teks, 1)]


def _segar(detik=60):
    return (SEKARANG - timedelta(seconds=detik)).isoformat()


def test_terkini_membawa_atribut_wajib_dan_verbatim():
    d = fr.terkini_json("SMR", _unik(V1, V2), nama_gunung="Semeru", diambil=_segar(), sekarang=SEKARANG)
    for k in ("sumber", "diterbitkan", "diambil", "kedaluwarsa", "turunan", "disclaimer", "catatan_turunan"):
        assert k in d
    assert d["kedaluwarsa"] is False and d["turunan"] is True and d["sumber"] == "MAGMA Indonesia, PVMBG"
    assert d["versi_terkini"]["teks_verbatim"] == V2
    assert [(j["nilai_km"], j["bentuk"], j["makna"]) for j in d["versi_terkini"]["field"]] == [
        (13.0, "sektoral", "larangan"), (5.0, "radius", "larangan")]
    p = d["perubahan_dari_versi_sebelumnya"]
    assert p["entitas"]["jarak"] == {"dihapus": ["20 km", "8 km"], "ditambah": ["13 km", "5 km"]}
    assert p["ringkasan"].startswith("Perubahan pada jarak dihapus: 20 km, 8 km")


def test_terkini_kedaluwarsa_disembunyikan_dan_mode_beku():
    d = fr.terkini_json("SMR", _unik(V1, V2), diambil=_segar(3600), sekarang=SEKARANG)
    assert d["tampil"] is False and d["kedaluwarsa"] is True and "versi_terkini" not in d
    assert "lihat MAGMA" in d["alasan"]
    b = fr.terkini_json("SMR", _unik(V1, V2), diambil=_segar(3600), sekarang=SEKARANG, mode_beku=True)
    assert b["tampil"] is True and b["label_data"].startswith("Data per ")
    assert fr.terkini_json("SMR", _unik(V1, V2), diambil=None, sekarang=SEKARANG)["tampil"] is False


def test_terkini_belum_tersedia_bukan_kosong_diam():
    d = fr.terkini_json("XXX", [], sekarang=SEKARANG)
    assert d["status"] == "belum_tersedia" and d["tampil"] is False and "lihat MAGMA" in d["alasan"]


def test_versi_pertama_tanpa_pembanding():
    d = fr.terkini_json("SMR", _unik(V1), diambil=_segar(), sekarang=SEKARANG)
    assert d["perubahan_dari_versi_sebelumnya"]["ada_versi_sebelumnya"] is False


def test_atom_valid_urut_dan_aman_xml():
    x = fr.atom_perubahan({"SMR": ("Semeru", _unik(V1, V2)), "MER": ("Merapi", _unik("radius 3 km dari puncak"))},
                          base_url="https://lensa.example", sekarang=SEKARANG)
    root = DET.fromstring(x.encode("utf-8"))                     # XML valid, aman dari entitas berbahaya
    assert root.tag == "{http://www.w3.org/2005/Atom}feed"
    entri = root.findall("a:entry", NS)
    assert len(entri) == 3
    ids = [e.find("a:id", NS).text for e in entri]
    assert ids[0] == "urn:lensa:rekomendasi:SMR:v2"               # terbaru dulu
    isi = entri[0].find("a:content", NS).text
    assert "<script>x</script> & lainnya" in isi                  # verbatim, di-escape benar oleh serializer
    assert "Sumber: MAGMA Indonesia, PVMBG" in isi and "bukan kanal peringatan resmi PVMBG" in isi
    assert "Informasi turunan Lensa" in isi
    assert root.find("a:link[@rel='self']", NS).get("href") == "https://lensa.example/feed/perubahan-rekomendasi.atom"


def test_atom_batas_entri_dan_catatan_arsip():
    u = _unik(*[f"radius {i} km dari puncak" for i in range(1, 6)])
    u[3]["berganti_ganti"] = True
    x = fr.atom_perubahan({"SMR": ("Semeru", u)}, sekarang=SEKARANG, maks=3)
    assert len(DET.fromstring(x.encode()).findall("a:entry", NS)) == 3
    assert "berganti-ganti" in fr.atom_perubahan({"SMR": ("Semeru", u)}, sekarang=SEKARANG)


def test_feed_kosong_tetap_valid():
    x = fr.atom_perubahan({}, sekarang=SEKARANG)
    root = DET.fromstring(x.encode())
    assert root.findall("a:entry", NS) == []


def test_teks_buatan_lensa_tanpa_kata_terlarang():
    d = fr.terkini_json("SMR", _unik(V1, V2), diambil=_segar(), sekarang=SEKARANG)
    buatan = [fr.TURUNAN, fr.DISCLAIMER, d["perubahan_dari_versi_sebelumnya"]["ringkasan"],
              fr.ringkas_perubahan(V1, V1)["ringkasan"], fr.ringkas_perubahan(None, V1)["ringkasan"],
              fr.terkini_json("X", [], sekarang=SEKARANG)["alasan"],
              fr.terkini_json("SMR", _unik(V1), diambil=_segar(3600), sekarang=SEKARANG)["alasan"]]
    for t in buatan:
        for w in TERLARANG:
            assert not re.search(rf"\b{w}\b", t, re.I), f"'{w}' di: {t}"
