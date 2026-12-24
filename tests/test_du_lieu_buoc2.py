"""Kho: đơn vị, quân nhân, nhập lô, dữ liệu mẫu, biểu mẫu Excel."""

from datetime import date

import pytest

from quanlygoidien.du_lieu import du_lieu_mau, excel
from quanlygoidien.nghiep_vu import nhap_lieu


def _co_cau(kho):
    c = kho.dai_doi()["id"]
    b1 = kho.them_don_vi("Trung đội 1", "b1", "trung_doi", c)
    a1 = kho.them_don_vi("Tiểu đội 1", "a1", "tieu_doi", b1)
    return c, b1, a1


def test_cay_va_tra_don_vi(kho):
    c, b1, a1 = _co_cau(kho)
    cay = kho.cay_don_vi()
    assert [(d["ky_hieu_day_du"], d["muc"]) for d in cay] == [("c1", 0), ("b1", 1), ("a1 b1", 2)]
    assert kho.tra_don_vi("a1 b1")[0] == a1
    assert kho.tra_don_vi("Trung đội 1")[0] == b1
    assert kho.tra_don_vi("a1")[0] == a1            # duy nhất nên khớp
    b2 = kho.them_don_vi("Trung đội 2", "b2", "trung_doi", c)
    kho.them_don_vi("Tiểu đội 1", "a1", "tieu_doi", b2)
    assert kho.tra_don_vi("a1")[0] is None          # mơ hồ
    assert kho.goi_y_don_vi_moi("trung_doi", c) == ("Trung đội 3", "b3")
    assert set(kho.id_nhanh(b1)) == {b1, a1}


def test_rang_buoc_don_vi(kho):
    c, b1, a1 = _co_cau(kho)
    with pytest.raises(ValueError):
        kho.them_don_vi("Trung đội 1", "b1", "trung_doi", c)   # trùng
    with pytest.raises(ValueError):
        kho.xoa_don_vi(b1)                                      # còn đơn vị con
    with pytest.raises(ValueError):
        kho.xoa_don_vi(c)                                       # gốc
    kho.luu_quan_nhan({"ho_ten": "Chiến sĩ A1-01", "don_vi_id": a1})
    with pytest.raises(ValueError):
        kho.xoa_don_vi(a1)                                      # còn quân nhân
    kho.sua_don_vi(b1, "Trung đội Một", "b1")
    assert kho.lay_don_vi(b1)["ten"] == "Trung đội Một"


def test_luu_sua_xoa_quan_nhan(kho):
    _, _, a1 = _co_cau(kho)
    qid = kho.luu_quan_nhan({"ho_ten": "chiến sĩ a1-01", "cap_bac": "binh_nhi", "don_vi_id": a1},
                            [{"quan_he": "me", "so_dien_thoai": "0901112222"}])
    qn = kho.lay_quan_nhan(qid)
    assert qn["ho_ten"] == "Chiến Sĩ A1-01" and len(qn["nguoi_than"]) == 1
    nt_id = qn["nguoi_than"][0]["id"]
    kho.luu_quan_nhan({"ho_ten": "Chiến sĩ A1-01", "don_vi_id": a1},
                      [{"quan_he": "me", "so_dien_thoai": "0901112222"},
                       {"quan_he": "bo", "so_dien_thoai": "0901113333"}], qid)
    ds = kho.danh_ba(qid)
    assert len(ds) == 2 and ds[0]["id"] == nt_id           # giữ id cũ
    hang = kho.danh_sach_quan_nhan(tu_khoa="a1-01")
    assert len(hang) == 1 and hang[0]["danh_gia"].muc == "chua_co" and hang[0]["ky_hieu_don_vi"] == "a1 b1"
    kho._kn.execute("INSERT INTO cuoc_goi(quan_nhan_id, so_dien_thoai, bat_dau_luc, thoi_luong) "
                    "VALUES (?, '0901112222', '2026-12-20T19:00:00', 300)", (qid,))
    kho._kn.commit()
    with pytest.raises(ValueError):
        kho.xoa_quan_nhan(qid)                                   # đã có cuộc gọi
    q2 = kho.luu_quan_nhan({"ho_ten": "Chiến sĩ A1-02", "don_vi_id": a1})
    kho.xoa_quan_nhan(q2)
    assert kho.lay_quan_nhan(q2) is None


def test_nhap_lo_va_bieu_mau(kho, tmp_path):
    _, _, a1 = _co_cau(kho)
    duong_dan = tmp_path / "mau.xlsx"
    excel.tao_bieu_mau(duong_dan, ["a1 b1"])
    trang = excel.doc_bang_tinh(duong_dan)
    ten_trang = next(iter(trang))
    trang[ten_trang].append([1, "Chiến sĩ A1-05", "B2", "cs", "a1 b1", "", "", "Mẹ", "Mẹ A", "0901115555"])
    kq = nhap_lieu.phan_tich(trang, kho.tra_don_vi, None, kho.khoa_ho_ten_da_co())
    assert not kq.loi_chung and len(kq.dong_se_nhap) == 1
    so = kho.nhap_quan_nhan_lo([
        {"ho_ten": d.ho_ten, "cap_bac": d.cap_bac, "chuc_vu": d.chuc_vu, "don_vi_id": d.don_vi_id,
         "nguoi_than": d.nguoi_than} for d in kq.dong_se_nhap])
    assert so == 1 and kho.dem_quan_nhan() == 1
    with pytest.raises(ValueError):
        excel.doc_bang_tinh(tmp_path / "x.xls")


def test_du_lieu_mau(kho):
    du_lieu_mau.nap(kho)
    so = kho.dem_quan_nhan()
    assert 40 <= so <= 50
    du_lieu_mau.nap(kho)                                         # lần hai không nạp chồng
    assert kho.dem_quan_nhan() == so
    assert kho.buoi_goi_gan_day(3)
    assert kho.can_chu_y(hom_nay=date.today())[0]["dau_hieu"][0].chu == "Chưa gọi về nhà lần nào"
    assert all(q["la_chien_si"] for q in kho.danh_sach_quan_tam())
