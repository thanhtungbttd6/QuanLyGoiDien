"""Sổ thật và sổ mẫu: tách riêng, chuyển qua lại, sổ mẫu tự dời ngày cho sát hôm nay."""

from datetime import date, timedelta

import pytest

from quanlygoidien import cau_hinh
from quanlygoidien.du_lieu.so_mau import mo_so
from quanlygoidien.nghiep_vu.thoi_gian import THU

NAY = date(2026, 12, 31)


@pytest.fixture(autouse=True)
def thu_muc(tmp_path, monkeypatch):
    monkeypatch.setenv("QLGD_THU_MUC_DU_LIEU", str(tmp_path))


def _ngay(kho) -> list[str]:
    return [b["ngay"] for b in kho.cac_buoi_goi()]


def test_hai_so_tach_rieng():
    that = mo_so("that")
    that.them_don_vi("Trung đội 9", "b9", "trung_doi", that.dai_doi()["id"])
    that.dong()
    mau = mo_so("mau", hom_nay=NAY)
    assert mau.la_mau and mau.dem_quan_nhan() == 35
    mau.dong()
    that = mo_so("that")
    assert not that.la_mau and that.dem_quan_nhan() == 0 and any(d["ky_hieu"] == "b9" for d in that.cay_don_vi())
    that.dong()


def test_tu_doi_ngay_va_giu_phan_nhap_thu():
    k = mo_so("mau", hom_nay=NAY)
    assert _ngay(k)[-1] == "2026-12-30"
    cu, cuoc = _ngay(k), k.cuoc_goi_thong_ke()
    q = k.danh_sach_quan_nhan()[0]["id"]
    k.dat_ghi_chu_quan_nhan(q, "nhập thử")
    k.dong()
    sau = NAY + timedelta(days=40)
    k = mo_so("mau", hom_nay=sau)
    assert _ngay(k) == [(date.fromisoformat(n) + timedelta(days=40)).isoformat() for n in cu]
    assert [c.ngay for c in k.cuoc_goi_thong_ke()] == [c.ngay + timedelta(days=40) for c in cuoc]
    hom_qua = sau - timedelta(days=1)
    assert k.cac_buoi_goi()[-1]["ten"] == f"Tối {THU[hom_qua.weekday()]} {hom_qua:%d/%m}"
    assert k.lay_quan_nhan(q)["ghi_chu"] == "nhập thử"
    k.dong()
    k = mo_so("mau", moi=True, hom_nay=sau)
    assert k.lay_quan_nhan(q)["ghi_chu"] == ""
    k.dong()


def test_nhap_ngu_khong_o_tuong_lai():
    k = mo_so("mau", hom_nay=date(2027, 1, 5))
    assert max(q["ngay_nhap_ngu"] for q in k.danh_sach_quan_nhan()) == "2026-02"
    k.dong()


def test_nut_chuyen(tmp_path):
    from quanlygoidien.ung_dung import PhienLamViec, tao_app
    app = tao_app(["kiem-thu"])
    phien = PhienLamViec("that", man_chao=False)
    dau = phien.cua_so
    phien.cua_so.nut_so.click()
    app.processEvents()
    assert phien.cua_so is not dau and phien.kho.la_mau and "DỮ LIỆU MẪU" in phien.cua_so.windowTitle()
    assert cau_hinh.so_dang_dung() == "mau"             # lần mở sau vào đúng sổ này
    phien.cua_so.mo("cai_dat")
    phien.cua_so.man_hinh["cai_dat"].tao_lai_mau.emit()
    app.processEvents()
    assert phien.kho.la_mau and phien.kho.dem_quan_nhan() == 35
    b = phien.kho.tao_buoi_goi({"ten": "T", "ngay": date.today(), "gio_bat_dau": "19:00", "phut_toan_buoi": 60,
                                "phut_moi_cuoc": 5})
    from quanlygoidien.giao_dien import cua_so_chinh
    bao = []
    with pytest.MonkeyPatch.context() as mp:            # đang có buổi gọi thì không cho chuyển
        mp.setattr(cua_so_chinh, "bao_loi", lambda *a: bao.append(a))
        phien.cua_so.nut_so.click()
        app.processEvents()
    assert bao and phien.kho.la_mau
    phien.kho.huy_buoi(b)
    phien.cua_so.nut_so.click()
    app.processEvents()
    assert not phien.kho.la_mau and phien.kho.dem_quan_nhan() == 0
    phien.cua_so.close()
    phien.dong()
