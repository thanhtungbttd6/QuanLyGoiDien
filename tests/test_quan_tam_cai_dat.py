"""Chỉ tính chiến sĩ, dấu hiệu cần quan tâm, màn Lịch sử, Cài đặt, sao lưu, buổi đang chạy khi ở màn khác / khi tắt."""

import sqlite3
from datetime import date, datetime, timedelta

import pytest

from quanlygoidien.du_lieu import du_lieu_mau, sao_luu
from quanlygoidien.nghiep_vu.quan_nhan import la_chien_si
from quanlygoidien.nghiep_vu.quan_tam import LanGoi, dau_hieu, muc_chung

NGAY = date(2026, 12, 24)


def test_la_chien_si():
    for cb, cv in (("binh_nhi", "cs"), ("thuong_si", "kđt"), ("trung_si", "bt"), ("", ""), ("", "at"), ("Tân binh", "cs")):
        assert la_chien_si(cb, cv), (cb, cv)
    for cb, cv in (("thieu_uy", "bt"), ("qncn", "y tá"), ("Thiếu tá", ""), ("1//", ""), ("", "ctv")):
        assert not la_chien_si(cb, cv), (cb, cv)


def _lan(*lui, da=True, ghi=""):
    return [LanGoi(NGAY - timedelta(days=n), da, ghi) for n in lui]


def test_dau_hieu():
    buoi = {NGAY - timedelta(days=n) for n in range(0, 42, 3)}
    chu = lambda lan, ngay, tuoi=60, **k: [d.chu for d in dau_hieu(lan, ngay, buoi, tuoi, NGAY, **k)]  # noqa: E731
    assert chu([], None) == ["Chưa gọi về nhà lần nào"] and chu([], None, tuoi=3) == []       # sổ mới dùng
    assert chu(_lan(1, 4, 8, 15, 20, 30), 1) == []
    assert chu(_lan(12), 12) == ["12 ngày chưa gọi"] and chu(_lan(12), 12, chu_y=14) == []
    assert muc_chung(dau_hieu([], 25, buoi, 60, NGAY)) == "canh_bao"
    assert chu(_lan(1, 2, da=False) + _lan(5, 8), 5)[0].startswith("2 lần gần nhất")
    assert chu(_lan(1, da=False) + _lan(5, 8), 5) == []
    assert chu(_lan(3, 15, 18, 21, 24, 27, 30), 3)[0].startswith("Gọi thưa hẳn")
    assert chu(_lan(3, ghi="Nhà có việc"), 3) == ["Ghi chú 21/12: Nhà có việc"]
    # cả đơn vị ít buổi thì không ai bị coi là gọi thưa
    it = {NGAY - timedelta(days=n) for n in (3, 15, 18, 21, 24, 27, 30)}
    assert dau_hieu(_lan(3, 15, 18, 21, 24, 27, 30), 3, it, 60, NGAY) == []


def test_can_bo_khong_tinh_vao_goi(kho):
    c = kho.dai_doi()["id"]
    nt = [{"quan_he": "me", "so_dien_thoai": "0900000001"}]
    cs = kho.luu_quan_nhan({"ho_ten": "Chiến sĩ", "cap_bac": "binh_nhi", "don_vi_id": c}, nt)
    cb = kho.luu_quan_nhan({"ho_ten": "Cán bộ", "cap_bac": "dai_uy", "don_vi_id": c}, nt)
    b = kho.tao_buoi_goi({"ten": "T", "ngay": NGAY, "gio_bat_dau": "19:00", "phut_toan_buoi": 60, "phut_moi_cuoc": 5})
    kho.dat_so_may(b, 2)
    assert [q["id"] for q in kho.theo_doi_buoi(b)] == [cs]
    with pytest.raises(ValueError):
        kho.bat_dau_goi(b, 1, cb, kho.danh_ba(cb)[0]["id"])
    kho._kn.execute("INSERT INTO cuoc_goi(buoi_goi_id, quan_nhan_id, so_dien_thoai, bat_dau_luc, thoi_luong)"
                    " VALUES (?, ?, '0900000001', '2026-12-24T19:00:00', 60)", (b, cb))    # sổ cũ có cuộc của cán bộ
    kho._kn.commit()
    assert kho.cuoc_goi_thong_ke() == [] and kho.lay_buoi_goi(b)["so_cuoc"] == 0
    so = kho.so_lieu_tong_quan(NGAY)
    assert (so["quan_so"], so["cuoc_goi_tuan"], so["binh_quan_giay_tuan"]) == (1, 0, 0)
    assert len(kho.danh_sach_quan_nhan()) == 2                    # hồ sơ cán bộ vẫn còn
    assert kho.cay_don_vi()[0]["so_chien_si_tong"] == 1 and kho.cay_don_vi()[0]["quan_so_tong"] == 2


@pytest.fixture()
def buoi_dang_goi(kho):
    du_lieu_mau.nap(kho)
    luc = datetime.now() - timedelta(minutes=2)
    b = kho.tao_buoi_goi({"ten": "Thử", "ngay": luc.date(), "gio_bat_dau": f"{luc:%H:%M}", "phut_toan_buoi": 60,
                          "phut_moi_cuoc": 5})
    kho.dat_so_may(b, 1)
    q = kho.theo_doi_buoi(b)[0]["id"]
    kho.bat_dau_goi(b, 1, q, kho.danh_ba(q)[0]["id"], luc=luc)
    return b


@pytest.fixture()
def cua_so(kho):
    from quanlygoidien.ung_dung import tao_app
    tao_app(["kiem-thu"])
    from quanlygoidien.giao_dien.cua_so_chinh import CuaSoChinh
    return lambda: CuaSoChinh(kho, man_chao=False)


def _tat(cua_so, monkeypatch, viec):
    from quanlygoidien.giao_dien.man_hinh.buoi_dang_chay import HopThoaiTatPhanMem
    monkeypatch.setattr(HopThoaiTatPhanMem, "exec", lambda hop: setattr(hop, "viec", viec))
    return cua_so.close()


def test_the_cam_va_tat_phan_mem(kho, buoi_dang_goi, cua_so, monkeypatch):
    b = buoi_dang_goi
    w = cua_so()
    w.show()
    assert w.the_buoi.isVisible() and "1 máy đang gọi" in w.the_buoi.n_phu.text()
    w.the_buoi.bam.emit()
    man = w.man_hinh["buoi_goi"]
    assert w.ma_dang_mo == "buoi_goi" and man.currentWidget() is man.dieu_hanh and not w.the_buoi.isVisible()
    man._ve_danh_sach()
    assert w.the_buoi.isVisible()                                  # danh sách buổi cũng là "trang khác"
    kho._kn.execute("UPDATE cuoc_goi SET bat_dau_luc = ? WHERE ket_qua = 'dang_goi'",
                    ((datetime.now() - timedelta(minutes=6)).isoformat(timespec="seconds"),))
    man.dieu_hanh.lam_moi()
    w.mo("thong_ke")
    assert w.the_buoi.n_phu.text() == "Máy 1 đã hết giờ"

    assert not _tat(w, monkeypatch, "") and w.isVisible()         # chưa chọn thì không tắt được
    assert kho.buoi_dang_dien_ra()["id"] == b
    assert _tat(w, monkeypatch, "luu")
    d = kho.lay_buoi_goi(b)
    assert d["trang_thai"] == "da_ket_thuc" and d["so_cuoc"] == 1 and d["tong_giay"] >= 360


def test_tat_phan_mem_huy_buoi(kho, buoi_dang_goi, cua_so, monkeypatch):
    truoc = kho._kn.execute("SELECT COUNT(*) FROM cuoc_goi").fetchone()[0]
    w = cua_so()
    w.show()
    assert _tat(w, monkeypatch, "huy")
    assert kho.lay_buoi_goi(buoi_dang_goi) is None and kho.buoi_dang_dien_ra() is None
    assert kho._kn.execute("SELECT COUNT(*) FROM cuoc_goi").fetchone()[0] == truoc - 1


def test_man_lich_su(kho, cua_so):
    w = cua_so()
    w.show()
    w.mo("lich_su")                                                # sổ trống không lỗi
    du_lieu_mau.nap(kho)
    w.mo("lich_su")
    man = w.man_hinh["lich_su"]
    can = [q for q in kho.danh_sach_quan_tam() if q["dau_hieu"]]
    assert man.ds.count() == len(can) == 2 and man.n_ten.text() == can[0]["ho_ten"]
    on = next(q for q in kho.danh_sach_quan_tam() if not q["dau_hieu"])
    w._xem_chien_si(on["id"])
    assert man.n_ten.text() == on["ho_ten"] and man.ds_cuoc.count() == len(kho.cuoc_goi_cua_nguoi(on["id"]))
    so = kho.danh_ba(on["id"])[0]["so_dien_thoai"]
    man.o_tim.setText(f"{so[:4]} {so[4:7]} {so[7:]}")
    assert man.ds.count() == 1 and man.n_ten.text() == on["ho_ten"]
    man.o_ghi_chu.setText("Đã gặp, động viên")
    man._luu_ghi_chu()
    assert kho.lay_quan_nhan(on["id"])["ghi_chu"] == "Đã gặp, động viên" and not man.b_luu.isEnabled()
    man.o_tim.setText("không có ai tên này")
    assert man.ds.count() == 0 and man.ngan.currentIndex() == 0
    w.close()


def test_man_cai_dat(kho, cua_so):
    w = cua_so()
    w.show()
    w.mo("cai_dat")
    man = w.man_hinh["cai_dat"]
    man.o_ten.setText("Đại đội 5")
    man._luu_ten()
    assert w.nhan_don_vi.text() == "Đại đội 5"
    man.o_can_bo.setText("ctv A")
    man._luu_can_bo()
    assert kho.nguoi_dang_dung == "ctv A"
    man.o_chu_y.so.setValue(30)
    assert kho.nguong_ngay() == (30, 31)                           # luôn muộn hơn mức chú ý
    man.o_canh_bao.so.setValue(20)
    assert kho.nguong_ngay() == (19, 20)
    man.o_toan.so.setValue(30)
    man.o_moi.so.setValue(45)
    assert kho.lay_thong_tin("phut_toan_buoi") == "45"
    w.close()


def test_sao_luu_khoi_phuc(kho, tmp_path):
    du_lieu_mau.nap(kho)
    so = kho.dem_quan_nhan()
    ban = sao_luu.sao_luu(kho, tmp_path / "ban.db")
    assert sao_luu.xem_ban_sao(ban)["quan_nhan"] == so
    q = kho.luu_quan_nhan({"ho_ten": "Người mới", "don_vi_id": kho.dai_doi()["id"]})
    cu = sao_luu.khoi_phuc(kho, ban)
    assert kho.dem_quan_nhan() == so and kho.lay_quan_nhan(q) is None
    assert sao_luu.xem_ban_sao(cu)["quan_nhan"] == so + 1          # sổ trước khi thay vẫn còn
    kho.luu_quan_nhan({"ho_ten": "Ghi tiếp", "don_vi_id": kho.dai_doi()["id"]})
    assert not list(tmp_path.glob("*.tam"))
    (tmp_path / "sai.db").write_text("không phải sổ", encoding="utf-8")
    sqlite3.connect(tmp_path / "rong.db").execute("CREATE TABLE a(b)").connection.close()
    for ten in ("sai.db", "rong.db"):
        with pytest.raises(ValueError):
            sao_luu.khoi_phuc(kho, tmp_path / ten)
    with pytest.raises(ValueError):
        sao_luu.sao_luu(kho, kho.duong_dan)
    kho.tao_buoi_goi({"ten": "T", "ngay": NGAY, "gio_bat_dau": "19:00", "phut_toan_buoi": 60, "phut_moi_cuoc": 5})
    with pytest.raises(ValueError):
        sao_luu.khoi_phuc(kho, ban)


def test_cat_so_cu(tmp_path, monkeypatch):
    monkeypatch.setenv("QLGD_THU_MUC_DU_LIEU", str(tmp_path))
    from quanlygoidien.du_lieu.kho import Kho
    dd = tmp_path / "so.db"
    assert sao_luu.cat_so_cu(dd) is None
    k = Kho(dd)
    du_lieu_mau.nap(k)
    k.dong()
    cu = sao_luu.cat_so_cu(dd)
    assert cu.exists() and not dd.exists() and sao_luu.xem_ban_sao(cu)["quan_nhan"] == 35
