from datetime import date

from quanlygoidien.nghiep_vu import bao_mat, danh_muc, so_dien_thoai, thoi_gian


def test_dinh_dang_thoi_luong():
    assert thoi_gian.dinh_dang_thoi_luong(None) == "—"
    assert thoi_gian.dinh_dang_thoi_luong(0) == "0:00"
    assert thoi_gian.dinh_dang_thoi_luong(125) == "2:05"
    assert thoi_gian.dinh_dang_thoi_luong(3725) == "1:02:05"


def test_dinh_dang_thoi_luong_chu():
    assert thoi_gian.dinh_dang_thoi_luong_chu(None) == "0 phút"
    assert thoi_gian.dinh_dang_thoi_luong_chu(125) == "2 phút 5 giây"
    assert thoi_gian.dinh_dang_thoi_luong_chu(3660) == "1 giờ 1 phút"


def test_tuan_va_thang():
    assert thoi_gian.tuan_chua(date(2026, 12, 23)) == (date(2026, 12, 21), date(2026, 12, 27))
    assert thoi_gian.tuan_chua(date(2026, 12, 27)) == (date(2026, 12, 21), date(2026, 12, 27))
    assert thoi_gian.thang_chua(date(2026, 2, 10)) == (date(2026, 2, 1), date(2026, 2, 28))


def test_so_giay_va_so_ngay():
    assert thoi_gian.so_giay_giua("2026-12-23T19:00:00", "2026-12-23T19:04:30") == 270
    assert thoi_gian.so_giay_giua("2026-12-23T19:05:00", "2026-12-23T19:00:00") == 0
    assert thoi_gian.so_ngay_tu("2026-12-20T19:00:00", date(2026, 12, 23)) == 3
    assert thoi_gian.so_ngay_tu(None, date(2026, 12, 23)) is None


def test_dinh_dang_ngay():
    assert thoi_gian.dinh_dang_ngay(date(2026, 12, 21)) == "Thứ Hai, 21/12/2026"


def test_so_dien_thoai():
    assert so_dien_thoai.chuan_hoa("+84 912.345.678") == "0912345678"
    assert so_dien_thoai.chuan_hoa("84912345678") == "0912345678"
    assert so_dien_thoai.chuan_hoa("0912 345 678") == "0912345678"
    assert so_dien_thoai.hop_le("0912345678")
    assert so_dien_thoai.hop_le("02213 456 789")
    assert not so_dien_thoai.hop_le("12345")
    assert so_dien_thoai.dinh_dang("0912345678") == "0912 345 678"


def test_danh_muc_ma_khong_dau():
    for bang in (danh_muc.CAP_DON_VI, danh_muc.QUAN_HE, danh_muc.TRANG_THAI_BUOI_GOI, danh_muc.KET_QUA_CUOC_GOI):
        for ma in bang:
            assert ma.isascii() and ma == ma.lower()
    assert danh_muc.KET_QUA_TINH_LA_DA_GOI <= set(danh_muc.KET_QUA_CUOC_GOI)


def test_mat_khau():
    bam, muoi = bao_mat.bam_mat_khau("123456")
    assert bao_mat.kiem_tra_mat_khau("123456", bam, muoi)
    assert not bao_mat.kiem_tra_mat_khau("654321", bam, muoi)
