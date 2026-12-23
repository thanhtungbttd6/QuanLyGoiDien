"""Mở mọi màn hình offscreen – phải luôn qua."""

from PySide6.QtGui import QFontDatabase


def test_mo_moi_man_hinh(kho):
    from quanlygoidien.ung_dung import tao_app
    app = tao_app(["kiem-thu"])
    from quanlygoidien.giao_dien.cua_so_chinh import PHAN_HE, CuaSoChinh

    cua_so = CuaSoChinh(kho)
    cua_so.resize(1280, 800)
    cua_so.show()
    for ma, *_ in PHAN_HE:
        cua_so.mo(ma)
        app.processEvents()
        assert cua_so.ngan_xep.currentWidget() is cua_so.man_hinh[ma]
        assert cua_so.nut[ma].isChecked()
    cua_so.close()


def test_phong_chu_nhung(kho):
    from quanlygoidien.ung_dung import tao_app
    tao_app(["kiem-thu"])
    ho = set(QFontDatabase.families())
    assert "Plus Jakarta Sans" in ho
    assert "Lora" in ho


def test_bieu_tuong_ton_tai():
    from quanlygoidien.cau_hinh import thu_muc_tai_nguyen
    from quanlygoidien.giao_dien.cua_so_chinh import PHAN_HE
    for _, _, ten, _ in PHAN_HE:
        assert (thu_muc_tai_nguyen() / "bieu_tuong" / f"{ten}.svg").exists(), ten
