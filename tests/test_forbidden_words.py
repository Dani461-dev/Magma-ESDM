from lensa.forbidden_words import find_forbidden


def test_detects_forbidden_words():
    found = find_forbidden("Wilayah ini aman dan tidak berbahaya.")
    assert "aman" in found
    assert "tidak berbahaya" in found


def test_allows_neutral_text():
    assert find_forbidden("Data belum tersedia. Sumber: MAGMA PVMBG.") == []
