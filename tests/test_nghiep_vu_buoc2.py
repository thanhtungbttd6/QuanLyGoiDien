"""Quy tắc bước 2: văn bản, đơn vị, quân nhân, đánh giá gọi, đọc Excel thông minh (không CSDL, không Qt)."""

from datetime import date

import pytest

from quanlygoidien.nghiep_vu import don_vi, nhap_lieu, quan_nhan, thong_ke, van_ban


def test_van_ban():
    assert van_ban.gop_khoang_trang("  a   b ") == "a b"
    assert van_ban.khoa_so_khop("  Nguyễn  Văn ĐỨC ") == "nguyen van duc"
    assert van_ban.viet_hoa_ho_ten("nguyễn văn an") == "Nguyễn Văn An"


def test_don_vi_goi_y_va_ky_hieu():
    assert don_vi.goi_y_moi("trung_doi", ["b1", "b2"]) == ("Trung đội 3", "b3")
    assert don_vi.goi_y_moi("tieu_doi", []) == ("Tiểu đội 1", "a1")
    assert don_vi.ky_hieu_day_du(["c1", "b1", "a2"]) == "a2 b1"
    with pytest.raises(ValueError):
        don_vi.kiem_tra_ten("   ")
    with pytest.raises(ValueError):
        don_vi.kiem_tra_cap_con("trung_doi", "trung_doi")


def test_quan_nhan_nhan_dien():
    assert quan_nhan.nhan_dien_cap_bac("Binh nhì") == "binh_nhi"
    assert quan_nhan.nhan_dien_cap_bac("B2") == "binh_nhi"
    assert quan_nhan.nhan_dien_cap_bac("abc") is None
    assert quan_nhan.nhan_dien_quan_he("Mẹ") == "me"
    assert quan_nhan.chuan_hoa_thang_nam("02/2025") == "2025-02"
    assert quan_nhan.chuan_hoa_thang_nam(date(2025, 3, 1)) == "2025-03"


def test_kiem_tra_quan_nhan_va_nguoi_than():
    qn = quan_nhan.kiem_tra_quan_nhan({"ho_ten": "  trần  văn bình ", "don_vi_id": 3})
    assert qn["ho_ten"] == "Trần Văn Bình" and qn["trang_thai"] == "dang_cong_tac"
    with pytest.raises(ValueError):
        quan_nhan.kiem_tra_quan_nhan({"ho_ten": "A"})
    ds = quan_nhan.kiem_tra_nguoi_than([
        {"quan_he": "me", "so_dien_thoai": "090.111.2222"},
        {"quan_he": "bo", "so_dien_thoai": "0901113333"},
        {},
    ])
    assert [d["so_dien_thoai"] for d in ds] == ["0901112222", "0901113333"]
    assert [d["lien_he_chinh"] for d in ds] == [1, 0]
    with pytest.raises(ValueError):
        quan_nhan.kiem_tra_nguoi_than([{"so_dien_thoai": "0901112222"}, {"so_dien_thoai": "0901112222"}])
    with pytest.raises(ValueError):
        quan_nhan.kiem_tra_nguoi_than([{"so_dien_thoai": "12345"}])


def test_danh_gia_goi():
    hom_nay = date(2026, 12, 23)
    assert thong_ke.danh_gia_goi(0, 0, None, hom_nay).muc == "chua_co"
    on = thong_ke.danh_gia_goi(8, 8 * 300, "2026-12-20T19:00:00", hom_nay)
    assert on.muc == "on" and "TB 5:00/cuộc" in on.chu and "8 cuộc trong 4 tuần qua" in on.chu
    assert thong_ke.danh_gia_goi(1, 300, "2026-12-08T19:00:00", hom_nay).muc == "chu_y"
    assert thong_ke.danh_gia_goi(0, 0, "2026-11-20T19:00:00", hom_nay).muc == "canh_bao"
    assert thong_ke.danh_gia_goi(2, 2 * 900, "2026-12-22T19:00:00", hom_nay).muc == "chu_y"  # gọi dài


def _tra(chu):
    bang = {"b1": 11, "a1 b1": 12}
    k = van_ban.khoa_so_khop(chu)
    return (bang[k], "") if k in bang else (None, f"Không tìm thấy đơn vị \"{chu}\".")


def test_nhap_lieu_tieu_de_lech_va_cot_ghep():
    trang = {"Sheet1": [
        ["DANH SÁCH QUÂN NHÂN"],
        [None],
        ["TT", "Họ tên", "CB", "Chức vụ", "Đơn vị", "SĐT mẹ", "SĐT bố"],
        [1, "nguyễn văn an", "B2", "cs", "a1 b1", "901112222", "0901113333 / 0901114444"],
        [2, "Lê Văn Bình", "Binh nhất", "cs", "b9", None, None],
        [3, "Nguyễn Văn An", "B2", "cs", "a1 b1", None, None],
        [4, "Trần Văn Cường", "=A1", "cs", "b1", None, None],
        [None, None, None],
        [5, "Phạm Văn Dũng", "B1", "at", "b1", "12345", None],
    ]}
    kq = nhap_lieu.phan_tich(trang, _tra, None, {("pham van dung", 11)})
    assert kq.dong_tieu_de == 3 and not kq.loi_chung
    an, binh, an2, cuong, dung = kq.dong
    assert an.trang_thai == nhap_lieu.HOP_LE and an.don_vi_id == 12 and an.cap_bac == "binh_nhi"
    assert [n["so_dien_thoai"] for n in an.nguoi_than] == ["0901112222", "0901113333", "0901114444"]
    assert binh.trang_thai == nhap_lieu.LOI           # đơn vị không có
    assert an2.trang_thai == nhap_lieu.LOI            # trùng trong file
    assert cuong.trang_thai == nhap_lieu.LOI          # công thức
    assert dung.trang_thai == nhap_lieu.BO_QUA        # đã có trong CSDL
    assert len(kq.dong_se_nhap) == 1


def test_nhap_lieu_khong_tieu_de_va_thieu_don_vi():
    assert nhap_lieu.phan_tich({"S": [["a", "b"], [1, 2]]}, _tra, None, set()).loi_chung
    trang = {"S": [["Họ và tên", "Cấp bậc", "Chức vụ"], ["Lê Văn E", "B1", "cs"]]}
    assert nhap_lieu.phan_tich(trang, _tra, None, set()).loi_chung
    kq = nhap_lieu.phan_tich(trang, _tra, 11, set())
    assert kq.dong[0].don_vi_id == 11 and kq.dong[0].trang_thai == nhap_lieu.HOP_LE
