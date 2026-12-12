from app.gateway import MagmaGateway


def test_stakeholder_allowlist():
    allowed = MagmaGateway._allowed
    assert allowed("/api/v2/volcano/list")
    assert allowed("/api/v2/volcano/var/SMR/202612101200")
    assert allowed("/api/v2/ground-movement/filter")
    assert allowed("/api/v2/earthquake-tsunami/abc")
    assert allowed("/api/v2/area/provinces")
    assert allowed("/api/v2/geohazard-dashboard/statistics")
    assert allowed("/api/v2/home/esdm")
    assert allowed("/api/v2/press-release")
    assert not allowed("/api/login/stakeholder")
    assert not allowed("/api/v2/unknown")


def test_public_allowlist():
    allowed = MagmaGateway._public_allowed
    assert allowed("/api/public/cap/feed")
    assert allowed("/api/public/geohazard/my-location")
    assert allowed("/api/public/geohazard/map-layer/wms")
    assert not allowed("/api/v2/volcano/list")
