from app.services.parse_var import parse_gempa, parse_laporan


def test_parse_gempa_with_duration_and_type():
    rows = parse_gempa(
        [
            "4 kali gempa Hembusan dengan amplitudo 7.0-19.0 mm dan lama gempa 25.0-47.0 detik. ",
        ]
    )
    assert len(rows) == 1
    row = rows[0]
    assert row["count"] == 4
    assert row["type"] == "Hembusan"
    assert row["amplitudeMm"] == [7.0, 19.0]
    assert row["durationSeconds"] == [25.0, 47.0]
    assert row["dominantMm"] is None
    assert "4 kali gempa" in row["raw"]


def test_parse_gempa_tremor_dominant_no_duration():
    rows = parse_gempa(
        ["1 kali gempa Tremor Menerus dengan amplitudo 1.0-18.0 mm, dominan 3.0 mm. "]
    )
    assert len(rows) == 1
    assert rows[0]["type"] == "Tremor Menerus"
    assert rows[0]["dominantMm"] == 3.0
    assert rows[0]["durationSeconds"] == [None, None]


def test_parse_gempa_unmatched_sentence_ignored():
    assert parse_gempa(["Tidak ada gempa yang teramati."]) == []


def test_parse_laporan_keeps_raw_recommendation_length():
    result = parse_laporan(
        {
            "noticenumber": "202612102400",
            "tanggal": "2026-12-10",
            "gempa": {
                "deskripsi": [
                    "2 kali gempa Vulkanik Dangkal dengan amplitudo 3.0-6.0 mm dan lama gempa 5.0-9.0 detik."
                ]
            },
            "rekomendasi": "Masyarakat tidak mendekati kawah dalam radius 3 km.",
        }
    )
    assert result["noticenumber"] == "202612102400"
    assert result["rekomendasiLength"] == len(
        "Masyarakat tidak mendekati kawah dalam radius 3 km."
    )
    assert result["gempaParsed"][0]["type"] == "Vulkanik Dangkal"
