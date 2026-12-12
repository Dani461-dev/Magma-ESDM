from app.services.rekomendasi import (
    build_versions,
    diff_text,
    extract_structured,
    normalize_text,
)


def test_extract_structured_distance_sector_river_target():
    text = (
        "Rekomendasi\n"
        "1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk "
        "Kobokan, sejauh 13 km dari puncak. Masyarakat tidak beraktivitas pada jarak "
        "500 meter dari tepi sungai. Wisatawan dan pendaki tidak mendekati kawah dalam "
        "radius 3 km."
    )
    fields = extract_structured(text)
    kms = {item["km"] for item in fields["jarak_km"]}
    assert 13.0 in kms
    assert 0.5 in kms  # 500 meter -> km
    assert 3.0 in kms
    assert "tenggara" in fields["sektor"]
    assert any("Besuk" in river for river in fields["sungai"])
    assert "masyarakat" in fields["sasaran"]
    assert "wisatawan" in fields["sasaran"]
    assert "pendaki" in fields["sasaran"]


def test_extract_structured_fails_closed():
    fields = extract_structured("Tidak ada informasi jarak di sini.")
    assert fields["jarak_km"] == []
    assert fields["sungai"] == []
    assert fields["sektor"] == []


def _item(code: str, notice: str, date: str, text: str) -> dict:
    return {
        "gunung_api": {"code": code, "nama": "Semeru"},
        "laporan_terakhir": {"noticenumber": notice, "tanggal": date, "rekomendasi": text},
    }


def test_build_versions_dedup_and_diff():
    items = [
        _item("SMR", "202612091200", "2026-12-09", "Radius 2 km dari puncak."),
        _item("SMR", "202612091800", "2026-12-09", "Radius 2 km dari puncak."),
        _item("SMR", "202612101200", "2026-12-10", "Radius 3 km dari puncak."),
    ]
    versions = build_versions(items)
    assert len(versions) == 2  # two unique texts
    assert versions[-1]["terkini"] is True
    assert versions[-1]["diff"]["berubah"] is True
    assert any("Radius 3 km" in s for s in versions[-1]["diff"]["ditambahkan"])
    assert any("Radius 2 km" in s for s in versions[-1]["diff"]["dihapus"])


def test_normalize_and_hash_stable():
    a = normalize_text("  1. Radius 3 km  \n 2. Waspada lahar ")
    b = normalize_text("Radius 3 km Waspada lahar")
    assert a == b


def test_diff_text_similarity():
    same = diff_text("Radius 2 km.", "Radius 2 km.")
    assert same["berubah"] is False
    assert same["kemiripan"] == 1.0
