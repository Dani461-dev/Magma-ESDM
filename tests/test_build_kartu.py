from gunungapi.build_kartu import jendela_status


def _it(tgl, st):
    return {"laporan_terakhir": {"tanggal": tgl}, "gunung_api": {"status": st}}


def test_perubahan_status_pasti():
    lap = [_it("2026-01-01", 2), _it("2026-01-02", 2), _it("2026-01-03", 3), _it("2026-01-04", 3)]
    assert jendela_status(lap) == (2, True)


def test_celah_arsip_tidak_pasti():
    lap = [_it("2024-11-24", 2), _it("2026-01-08", 3), _it("2026-01-09", 3)]
    assert jendela_status(lap) == (1, False)


def test_celah_di_tengah_rangkaian_status_sama():
    lap = [_it("2021-05-01", 1), _it("2025-12-01", 1), _it("2025-12-02", 1)]
    assert jendela_status(lap) == (1, False)


def test_arsip_tidak_mencapai_perubahan():
    lap = [_it("2026-01-01", 1), _it("2026-01-02", 1)]
    assert jendela_status(lap) == (0, False)
