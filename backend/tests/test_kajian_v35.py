from app.services.kajian import categorize, haversine_km, is_relocation


def test_haversine_between_jakarta_bandung():
    # Jakarta (-6.2, 106.816) to Bandung (-6.917, 107.619) ~ 118-120 km
    distance = haversine_km(-6.2, 106.816, -6.917, 107.619)
    assert 110 < distance < 130


def test_relocation_flag():
    assert is_relocation("Laporan Pemeriksaan Lahan Relokasi di Garut")
    assert is_relocation("Kajian huntap untuk warga")
    assert not is_relocation("Pemeriksaan jalan desa")


def test_categorize_overlap():
    text = "Perlu drainase yang baik dan penanaman vegetasi di lereng."
    categories = categorize(text)
    assert "drainase dan air" in categories
    assert "vegetasi" in categories
    assert "penataan/perkuatan lereng" in categories
