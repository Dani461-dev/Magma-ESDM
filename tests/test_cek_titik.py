import json
from pathlib import Path

import pytest

from lensa import cek_titik as ct

FIX = Path(__file__).parent / "fixtures"
J = lambda n: json.loads((FIX / n).read_text(encoding="utf-8"))


@pytest.mark.parametrize("lat,lon", [("abc", 107), (None, 107), (40.0, 107.0), (-7.0, 20.0)])
def test_validasi_menolak(lat, lon):
    with pytest.raises(ct.InputTidakValid):
        ct.validasi(lat, lon)


def test_validasi_membulatkan():
    assert ct.validasi("-7.470012", "107.700049") == (-7.47, 107.7)


def test_bbox_urutan_lon_lat():
    p = ct.params_featureinfo("pmbgi:zkgt_indonesia", -7.47, 107.70)
    assert p["bbox"] == "107.6950,-7.4750,107.7050,-7.4650"
    assert (p["x"], p["y"], p["width"]) == (50, 50, 101)


def test_zkgt_tampil_apa_adanya():
    st, zona = ct.ringkas_fitur("pmbgi:zkgt_indonesia", J("wms_zkgt_garut.json"))
    assert st == "ada_zona"
    t = {x["label"]: x for x in zona[0]["tampil"]}
    assert t["Kelas zona"]["nilai"] == "Menengah"
    assert "objectid" not in zona[0]["atribut_lengkap"]


def test_krb_path_internal_disembunyikan():
    st, zona = ct.ringkas_fitur("pmbgi:KRB_GA_2023_KSP", J("wms_krb_semeru.json"))
    assert st == "ada_zona"
    assert "path" not in zona[0]["atribut_lengkap"]
    assert {x["label"] for x in zona[0]["tampil"]} == {"Gunung api", "Keterangan", "Tahun terbit"}


def test_garek_angka_status_tidak_pernah_tampil():
    st, zona = ct.ringkas_fitur("pmbgi:ga_rek", J("wms_garek_semeru.json"))
    assert "STSAPI" not in zona[0]["atribut_lengkap"]
    rek = next(x for x in zona[0]["tampil"] if x["label"] == "Rekomendasi pada peta")
    assert rek["terpotong"] is True


def test_tidak_ada_zona_bukan_gagal():
    st, zona = ct.ringkas_fitur("pmbgi:KRB_GA_2023_KSP", J("wms_krb_kosong_jakarta.json"))
    assert (st, zona) == ("tidak_ada_zona", [])


@pytest.mark.parametrize("body", ["<html>error</html>", {"error": 1}, None])
def test_respons_aneh_gagal_tertutup(body):
    assert ct.ringkas_fitur("pmbgi:zkgt_indonesia", body)[0] == "tidak_dapat_diperiksa"


class GwPalsu:
    def __init__(self, mode):
        self.mode = mode

    def get(self, path, params=None, **kw):
        assert path == ct.WMS_PATH and kw.get("auth") is False and kw.get("max_age_s") == ct.CACHE_S
        if self.mode == "error":
            raise ConnectionError("down")
        if self.mode == "500":
            return 500, "Internal Server Error"
        return 200, J("wms_zkgt_garut.json")


@pytest.mark.parametrize("mode", ["error", "500"])
def test_api_mati_tidak_pernah_bilang_tidak_ada_zona(mode):
    h = ct.cek_titik(GwPalsu(mode), -7.47, 107.7)
    assert all(r["status"] == "tidak_dapat_diperiksa" for r in h["hasil"])
    assert "belum dapat diperiksa" in ct.teks(h)
    assert "tidak berada di dalam zona" not in ct.teks(h)


def test_teks_tanpa_kata_penilaian():
    teks = ct.teks(ct.cek_titik(GwPalsu("ok"), -7.47, 107.7)).lower()
    # teks buatan Lensa (di luar nilai PVMBG) tidak boleh menilai
    lensa_saja = teks.replace(J("wms_zkgt_garut.json")["features"][0]["properties"]["keterangan"].lower(), "")
    for w in ("aman", "berbahaya", "prediksi", "berisiko"):
        assert w not in lensa_saja
