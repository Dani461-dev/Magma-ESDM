from app.services.recommendation import build_jejak, extract_fields


def _item(code: str, notice: str, date: str, text: str) -> dict:
    return {
        "gunung_api": {"code": code, "nama": "Semeru"},
        "laporan_terakhir": {
            "noticenumber": notice,
            "tanggal": date,
            "rekomendasi": text,
        },
    }


def test_extract_fields_radii_and_mentions():
    fields = extract_fields(
        "Masyarakat tidak mendekati kawah dalam radius 3 km. Wisatawan tidak beraktivitas di radius 5 km."
    )
    assert fields["radiiKm"] == [3.0, 5.0]
    assert fields["mentions"]["kawah"] == 1
    assert fields["mentions"]["wisatawan"] == 1


def test_build_jejak_diff_and_ordering():
    items = [
        _item(
            "SMR",
            "202612101200",
            "2026-12-10",
            "Masyarakat tidak mendekati kawah dalam radius 3 km. Waspada aliran lahar.",
        ),
        _item(
            "SMR",
            "202612091200",
            "2026-12-09",
            "Masyarakat tidak mendekati kawah dalam radius 2 km.",
        ),
    ]
    result = build_jejak(items)
    assert result["summary"]["total"] == 2
    assert result["summary"]["latestNoticenumber"] == "202612101200"
    # newest first in the returned list
    newest = result["versions"][0]
    assert newest["isCurrent"] is True
    assert newest["diff"]["changed"] is True
    assert any("radius 3 km" in s for s in newest["diff"]["addedSentences"])
    assert any("radius 2 km" in s for s in newest["diff"]["removedSentences"])


def test_build_jejak_skips_empty_recommendations():
    items = [_item("SMR", "1", "2026-12-09", ""), _item("SMR", "2", "2026-12-10", "Isi.")]
    result = build_jejak(items)
    assert result["summary"]["total"] == 1
    assert result["versions"][0]["noticenumber"] == "2"
