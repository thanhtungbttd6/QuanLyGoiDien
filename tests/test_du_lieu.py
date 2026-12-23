from datetime import date

import pytest

from quanlygoidien.du_lieu import csdl


def test_khoi_tao_luoc_do(kho):
    bang = {d[0] for d in kho._kn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"thong_tin", "don_vi", "quan_nhan", "nguoi_than", "buoi_goi", "buoi_goi_du_kien",
            "cuoc_goi", "nguoi_dung", "nhat_ky"} <= bang
    assert kho.lay_thong_tin("phien_ban_luoc_do") == str(csdl.PHIEN_BAN_LUOC_DO)


def test_mo_lai_khong_mat_du_lieu(tmp_path):
    from quanlygoidien.du_lieu.kho import Kho
    k = Kho(tmp_path / "a.db")
    k.dat_thong_tin("ten_don_vi", "Đại đội 1")
    k.dong()
    k = Kho(tmp_path / "a.db")
    assert k.ten_don_vi() == "Đại đội 1"
    k.dong()


def test_don_vi(kho):
    c = kho.them_don_vi("Đại đội 1", "c1", "dai_doi")
    kho.them_don_vi("Trung đội 1", "b1", "trung_doi", c, 1)
    ds = kho.danh_sach_don_vi()
    assert [d["ky_hieu"] for d in ds] == ["c1", "b1"]


def test_so_lieu_tong_quan(kho):
    kn = kho._kn
    c = kho.them_don_vi("Đại đội 1", "c1", "dai_doi")
    a = kn.execute("INSERT INTO quan_nhan(ho_ten, don_vi_id) VALUES ('Chiến sĩ A', ?)", (c,)).lastrowid
    kn.execute("INSERT INTO quan_nhan(ho_ten, don_vi_id) VALUES ('Chiến sĩ B', ?)", (c,))
    nt = kn.execute("INSERT INTO nguoi_than(quan_nhan_id, quan_he, so_dien_thoai) VALUES (?, 'me', '0912345678')",
                    (a,)).lastrowid
    b = kn.execute("INSERT INTO buoi_goi(ten, ngay, gio_bat_dau) VALUES ('Tối Thứ Ba', '2026-12-22', '19:00')").lastrowid
    kn.execute(
        "INSERT INTO cuoc_goi(buoi_goi_id, quan_nhan_id, nguoi_than_id, so_dien_thoai, bat_dau_luc, ket_thuc_luc, "
        "thoi_luong) VALUES (?, ?, ?, '0912345678', '2026-12-22T19:05:00', '2026-12-22T19:09:00', 240)",
        (b, a, nt),
    )
    # cuộc gọi tuần trước không tính
    kn.execute("INSERT INTO cuoc_goi(quan_nhan_id, so_dien_thoai, bat_dau_luc, thoi_luong) "
               "VALUES (?, '0912345678', '2026-12-15T19:00:00', 100)", (a,))
    kn.commit()
    so = kho.so_lieu_tong_quan(date(2026, 12, 23))
    assert so["quan_so"] == 2
    assert so["nguoi_than"] == 1
    assert so["cuoc_goi_tuan"] == 1
    assert so["thoi_luong_tuan"] == 240
    assert so["da_goi_tuan"] == 1 and so["chua_goi_tuan"] == 1
    assert so["buoi_goi_tuan"] == 1


def test_rang_buoc_khoa_ngoai(kho):
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        kho._kn.execute("INSERT INTO quan_nhan(ho_ten, don_vi_id) VALUES ('X', 999)")
