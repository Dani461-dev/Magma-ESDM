import datetime as dt

from app.normalize import envelope
from app.status import merge_volcanoes
from app.wms import _gfi_params, prakiraan_layer


def test_envelope_has_v35_keys():
    meta = envelope({"a": 1}, derived=True, published_at="2026-12-10")["meta"]
    assert meta["sumber"] == "MAGMA Indonesia, PVMBG"
    assert meta["diterbitkan"] == "2026-12-10"
    assert meta["turunan"] is True
    assert "diambil" in meta and "kedaluwarsa" in meta and "disclaimer" in meta
    # legacy aliases kept
    assert meta["source"] and "fetchedAt" in meta and "isStale" in meta


def test_prakiraan_layer_no_leading_zero():
    assert prakiraan_layer(dt.date(2026, 1, 5)) == "pmbgi:prakiraan_2026_1"
    assert prakiraan_layer(dt.date(2026, 12, 1)) == "pmbgi:prakiraan_2026_12"


def test_gfi_bbox_order_lon_lat():
    params = _gfi_params("pmbgi:zkgt_indonesia", -7.0, 107.0)
    min_lon, min_lat, max_lon, max_lat = [float(x) for x in params["bbox"].split(",")]
    assert min_lon < max_lon and min_lat < max_lat
    assert min_lon == 107.0 - 0.005
    assert params["request"] == "GetFeatureInfo"
    assert params["info_format"] == "application/json"


def test_merge_volcanoes_uses_status_date_text():
    volcanoes = [
        {"ga_code": "SMR", "ga_nama_gapi": "Semeru", "ga_lat_gapi": -8.1, "ga_lon_gapi": 112.9, "ga_status": 3}
    ]
    status_date = {
        "latest": [
            {"level": 3, "status": "Level III (Siaga)", "daftar_gunungapi": [{"name": "Semeru", "date": "2026-12-10"}]}
        ]
    }
    merged, groups = merge_volcanoes(volcanoes, status_date)
    assert groups[0]["status"] == "Level III (Siaga)"
    assert merged[0]["statusText"] == "Level III (Siaga)"
    assert merged[0]["statusDate"] == "2026-12-10"
