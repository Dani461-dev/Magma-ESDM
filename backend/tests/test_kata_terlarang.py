from app.services.kata_terlarang import scan, scan_many


def test_scan_flags_prediction_words():
    findings = scan("Sistem memprediksi erupsi akan meletus besok.")
    terms = {f["kata"] for f in findings}
    assert "memprediksi" in terms
    assert "akan meletus" in terms


def test_scan_skips_verbatim_quotes():
    assert scan("PVMBG: prediksi dapat berubah", is_verbatim=True) == []


def test_scan_does_not_flag_plain_aman_substring():
    # "keamanan" contains "aman" but is not a safety conclusion.
    assert scan("Utamakan keamanan warga.") == []


def test_scan_flags_level_in_narration_when_disallowed():
    findings = scan("Desa ini berstatus siaga.", allow_levels=False)
    assert any(f["jenis"] == "level_di_narasi" for f in findings)
    # level words are fine inside a status context
    assert scan("Kolom status: siaga", allow_levels=False) == []


def test_generated_texts_are_clean():
    from app.routers.kata_terlarang import _GENERATED_TEXTS
    report = scan_many([(label, text.format(kode="SMR", ditambahkan="", dihapus="") if "{kode}" in text else text) for label, text in _GENERATED_TEXTS])
    assert report["bersih"] is True, report["hasil"]
