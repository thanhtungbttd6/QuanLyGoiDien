"""Buổi gọi: quy tắc, đồng hồ, máy, cuộc gọi, theo dõi, nâng cấp lược đồ, luồng giao diện."""

import sqlite3
from datetime import date, datetime, timedelta

import pytest

from quanlygoidien.nghiep_vu import buoi_goi as qt

NGAY = date(2026, 12, 23)


def _du_lieu(**kw):
    return {"ten": "Tối nay", "ngay": NGAY, "gio_bat_dau": "19:00", "phut_toan_buoi": 90, "phut_moi_cuoc": 5, **kw}


@pytest.fixture()
def buoi(kho):
    """Đại đội 3 chiến sĩ, mỗi người một số; buổi đang diễn ra có 2 máy."""
    c = kho.dai_doi()["id"]
    qn = [kho.luu_quan_nhan({"ho_ten": f"Chiến sĩ {i}", "don_vi_id": c},
                            [{"quan_he": "me", "so_dien_thoai": f"090000000{i}"}]) for i in range(3)]
    b = kho.tao_buoi_goi(_du_lieu())
    kho.dat_so_may(b, 2)
    return b, qn


def _goi(kho, b, may, qn, luc, giay, **kw):
    c = kho.bat_dau_goi(b, may, qn, kho.danh_ba(qn)[0]["id"], luc=luc, **kw)
    kho.ket_thuc_goi(c, luc=luc + timedelta(seconds=giay))
    return c


def test_kiem_tra_buoi():
    b = qt.kiem_tra_buoi_goi(_du_lieu())
    assert b["gio_ket_thuc"] == "20:30" and b["thoi_luong_cho_phep"] == 300
    dau, cuoi = qt.khung_gio(qt.kiem_tra_buoi_goi(_du_lieu(gio_bat_dau="23:30")))
    assert cuoi - dau == timedelta(minutes=90)          # qua nửa đêm
    for sai in ({"ten": " "}, {"phut_toan_buoi": 0}, {"phut_moi_cuoc": 0}, {"phut_moi_cuoc": 60, "phut_toan_buoi": 30}):
        with pytest.raises(ValueError):
            qt.kiem_tra_buoi_goi(_du_lieu(**sai))


def test_dong_ho():
    dau = datetime(2026, 12, 23, 19, 0)
    c = {"bat_dau_luc": dau.isoformat(), "che_do_dem": "dem_nguoc", "thoi_luong_cho_phep": 300}
    doc = lambda giay, cuoc=c: (lambda d: (d.chu, d.muc))(qt.dong_ho(cuoc, dau + timedelta(seconds=giay)))  # noqa: E731
    assert doc(0) == ("5:00", "chay")
    assert doc(275) == ("0:25", "sap_het")
    assert doc(300) == ("+0:00", "het_gio")
    assert doc(312) == ("+0:12", "het_gio")
    assert doc(400, {**c, "che_do_dem": "bam_gio", "thoi_luong_cho_phep": None}) == ("6:40", "chay")


def test_goi_nhieu():
    assert qt.goi_nhieu(3, 1.0) and not qt.goi_nhieu(1, 0.1) and not qt.goi_nhieu(3, 2.5)


def test_mot_buoi_mot_luc(kho, buoi):
    b, _ = buoi
    with pytest.raises(ValueError):
        kho.tao_buoi_goi(_du_lieu(ten="Buổi khác"))
    kho.ket_thuc_buoi(b)
    b2 = kho.tao_buoi_goi(_du_lieu(ten="Buổi khác"))
    assert kho.lay_buoi_goi(b2)["so_may"] == 2             # bày sẵn số máy như buổi trước
    with pytest.raises(ValueError):
        kho.mo_lai_buoi(b, NGAY)
    kho.xoa_buoi_goi(b2)
    with pytest.raises(ValueError):
        kho.mo_lai_buoi(b, NGAY + timedelta(days=2))        # buổi cũ: ghi thêm sẽ sai ngày
    kho.mo_lai_buoi(b, NGAY + timedelta(days=1))
    assert kho.buoi_dang_dien_ra()["id"] == b


def test_may_va_cuoc_goi(kho, buoi):
    b, (a, x, y) = buoi
    with pytest.raises(ValueError):
        kho.dat_so_may(b, 9)
    luc = datetime(2026, 12, 23, 19, 0)
    nt = lambda q: kho.danh_ba(q)[0]["id"]  # noqa: E731
    c = kho.bat_dau_goi(b, 2, a, nt(a), luc=luc)
    for sai in ((2, x, nt(x)), (1, a, nt(a)), (1, x, nt(a)), (3, x, nt(x))):   # máy bận, đang gọi, sai người, sai máy
        with pytest.raises(ValueError):
            kho.bat_dau_goi(b, *sai)
    with pytest.raises(ValueError):
        kho.dat_so_may(b, 1)
    with pytest.raises(ValueError):
        kho.ket_thuc_buoi(b)
    kho.cong_thoi_gian(c, 60)
    assert kho.cuoc_dang_goi(b)[2]["thoi_luong_cho_phep"] == 360
    assert kho.lay_buoi_goi(b)["so_cuoc"] == 0            # đang gọi chưa tính vào thống kê
    kho.dat_ghi_chu_cuoc(c, " nhà có việc ")
    assert kho.ket_thuc_goi(c, luc=luc + timedelta(seconds=200)) == 200
    with pytest.raises(ValueError):
        kho.ket_thuc_goi(c)
    d = kho.cuoc_goi_cua_buoi(b)[0]
    assert (d["ket_qua"], d["thoi_luong"], d["may"], d["ghi_chu"]) == ("da_goi", 200, 2, "nhà có việc")
    c2 = kho.bat_dau_goi(b, 1, x, nt(x), "bam_gio", 300, luc)
    assert kho.ket_thuc_goi(c2, "khong_nghe_may", luc + timedelta(seconds=30)) == 0
    assert kho.lay_buoi_goi(b)["so_nguoi"] == 1
    kho.xoa_cuoc_goi(c)
    assert kho.lay_buoi_goi(b)["so_nguoi"] == 0


def test_them_nguoi_than_khi_goi(kho, buoi):
    _, (a, *_r) = buoi
    ma = kho.them_nguoi_than(a, {"quan_he": "bo", "ho_ten": "trần văn b", "so_dien_thoai": "+84 901 234 567"})
    ds = kho.lay_quan_nhan(a)["nguoi_than"]
    assert [(n["quan_he"], n["lien_he_chinh"]) for n in ds] == [("me", 1), ("bo", 0)]
    assert ds[1]["id"] == ma and ds[1]["so_dien_thoai"] == "0901234567"
    for so in ("0901234567", "123", ""):
        with pytest.raises(ValueError):
            kho.them_nguoi_than(a, {"quan_he": "bo", "so_dien_thoai": so})


def test_theo_doi_va_buoi_truoc(kho, buoi):
    b, (a, x, y) = buoi
    assert kho.chua_goi_buoi_truoc() is None
    luc = datetime(2026, 12, 22, 19, 0)
    kho.sua_buoi_goi(b, _du_lieu(ngay=date(2026, 12, 22)))
    _goi(kho, b, 1, a, luc, 100)
    _goi(kho, b, 1, a, luc + timedelta(minutes=5), 100)
    _goi(kho, b, 2, x, luc, 50)
    kho.ket_thuc_buoi(b)
    t = kho.chua_goi_buoi_truoc()
    assert t["so_chua"] == 1 and t["buoi"]["id"] == b
    b2 = kho.tao_buoi_goi(_du_lieu())
    kho.dat_so_may(b2, 1)
    _goi(kho, b2, 1, a, luc + timedelta(days=1), 60)
    ds = {q["id"]: q for q in kho.theo_doi_buoi(b2, NGAY)}
    assert ds[a]["buoi_nay"] == (1, 60) and ds[a]["buoi_truoc"] == (2, 200) and ds[a]["tuan"] == (3, 260)
    assert ds[a]["goi_nhieu"] and not ds[x]["goi_nhieu"]
    assert ds[y]["buoi_truoc"] == (0, 0)
    assert next(iter(ds)) == y                              # chưa gọi bao giờ: ưu tiên đầu
    assert [ds[q]["nhom"] for q in (a, x, y)] == ["da", "lan_luot", "uu_tien"]
    assert [q["id"] for q in qt.nguoi_tiep_theo(list(ds.values()), 3)] == [y, x]
    c = kho.bat_dau_goi(b2, 1, x, kho.danh_ba(x)[0]["id"], luc=luc + timedelta(days=1, minutes=5))
    kho.ket_thuc_goi(c, "khong_nghe_may")
    c = kho.bat_dau_goi(b2, 1, y, kho.danh_ba(y)[0]["id"])
    ds = kho.theo_doi_buoi(b2, NGAY)
    assert [(q["id"], q["nhom"]) for q in ds][0] == (x, "goi_lai") and {q["id"]: q["nhom"] for q in ds}[y] == "dang"
    kho.xoa_cuoc_goi(c)
    assert kho.chua_goi_buoi_truoc()["buoi"]["id"] == b      # buổi đang diễn ra chưa phải "buổi trước"


def test_don_cuoc_treo(kho, buoi):
    b, (a, x, _) = buoi
    luc = datetime(2026, 12, 23, 19, 0)
    for may, q in ((1, a), (2, x)):
        kho.bat_dau_goi(b, may, q, kho.danh_ba(q)[0]["id"], luc=luc + timedelta(hours=may * 2))
    assert kho.don_cuoc_treo(luc + timedelta(hours=6)) == 1   # chỉ cuộc bắt đầu từ 4 giờ trước
    assert list(kho.cuoc_dang_goi(b)) == [2]
    assert kho.cuoc_goi_cua_buoi(b)[0]["thoi_luong"] == 300


def test_dong_buoi_bo_quen(kho, buoi):
    b, _ = buoi                                              # 19:00 – 20:30
    assert kho.don_buoi_bo_quen(datetime(2026, 12, 23, 22, 0)) == 0
    assert kho.don_buoi_bo_quen(datetime(2026, 12, 24, 7, 0)) == 1 and kho.buoi_dang_dien_ra() is None


def test_xep_nhom():
    q = {"may": None, "buoi_nay": (0, 0), "buoi_truoc": (1, 60), "khong_nghe_luc": None, "goi_nhieu": False}
    nhom = lambda truoc=True, **k: qt.xep_nhom({**q, **k}, truoc)  # noqa: E731
    assert nhom() == "lan_luot" and nhom(goi_nhieu=True) == "nhuong"
    assert nhom(buoi_truoc=(0, 0)) == "uu_tien" and nhom(False, buoi_truoc=(0, 0)) == "lan_luot"
    assert nhom(khong_nghe_luc="x") == "goi_lai" and nhom(buoi_nay=(1, 9), khong_nghe_luc="x") == "da"
    assert nhom(may=2, buoi_nay=(1, 9)) == "dang"


def test_nang_cap_luoc_do_1(tmp_path):
    from quanlygoidien.du_lieu import csdl
    from quanlygoidien.du_lieu.kho import Kho
    cu = csdl.LUOC_DO
    for dong in [d for d in cu.splitlines() if d.strip().startswith(("so_may ", "may "))]:
        cu = cu.replace(dong + "\n", "")
    cu = cu.replace("nguoi_ghi TEXT NOT NULL DEFAULT '',\n", "nguoi_ghi TEXT NOT NULL DEFAULT '',\n")
    kn = sqlite3.connect(tmp_path / "cu.db")
    kn.executescript(cu)
    kn.execute("INSERT INTO buoi_goi(ten, ngay, gio_bat_dau) VALUES ('Cũ', '2026-12-01', '19:00')")
    kn.commit()
    assert "so_may" not in {d[1] for d in kn.execute("PRAGMA table_info(buoi_goi)")}
    kn.close()
    for _ in range(2):                                      # mở hai lần đều được
        k = Kho(tmp_path / "cu.db")
        assert k.buoi_goi_gan_day()[0]["so_may"] == 0
        assert k.lay_thong_tin("phien_ban_luoc_do") == "2"
        k.dong()


def test_luong_giao_dien(kho, monkeypatch):
    """Tạo buổi → thêm máy → chọn người, thêm người thân mới → gọi → hết giờ báo → kết thúc → sổ."""
    from quanlygoidien.ung_dung import tao_app
    app = tao_app(["kiem-thu"])
    from quanlygoidien.giao_dien import am_thanh
    from quanlygoidien.giao_dien.cua_so_chinh import CuaSoChinh
    from quanlygoidien.giao_dien.man_hinh import dieu_hanh
    from quanlygoidien.giao_dien.man_hinh.hop_thoai_goi import HopThoaiDangGoi
    from quanlygoidien.giao_dien.man_hinh.hop_thoai_chon_goi import HopThoaiChonGoi

    qid = kho.luu_quan_nhan({"ho_ten": "Chiến sĩ A", "don_vi_id": kho.dai_doi()["id"]}, [])
    cua_so = CuaSoChinh(kho, man_chao=False)
    cua_so.show()
    man = cua_so.man_hinh["buoi_goi"]
    luc = datetime.now()
    b = kho.tao_buoi_goi({"ten": "Thử", "ngay": luc.date(), "gio_bat_dau": f"{luc:%H:%M}", "phut_toan_buoi": 60,
                          "phut_moi_cuoc": 5})
    man.mo_buoi(b)
    cua_so.mo("buoi_goi")
    dh = man.dieu_hanh
    for _ in range(8):
        dh.them_may()
    assert len(dh.may) == 8 and not dh.o_them.isVisible()

    hop = HopThoaiChonGoi(cua_so, kho, dh.buoi, 3, qid)
    assert not hop.nut_goi.isEnabled()                      # chưa có người thân
    hop.o_so.setText("0901 112 222")
    hop._luu_nguoi_than()
    assert hop.nut_goi.isEnabled() and len(kho.danh_ba(qid)) == 1
    hop.b_nguoc.click()
    hop.bat_dau()
    dh.lam_moi()
    assert dh.may[2].cuoc["ho_ten"] == "Chiến Sĩ A"

    da_bao = []
    monkeypatch.setattr(am_thanh, "bao_het_gio", da_bao.append)
    kho._kn.execute("UPDATE cuoc_goi SET bat_dau_luc = ?", ((luc - timedelta(seconds=301)).isoformat(timespec="seconds"),))
    dh.lam_moi()
    dh._tich()
    assert da_bao == [3]                                    # báo đúng một lần cho lần đầu
    dang = HopThoaiDangGoi(cua_so, kho, dh.may[2].cuoc)
    dang.da_them_gio.connect(dh._bay_may)
    dang._them_gio(2)
    assert dh.may[2]._muc == "chay"
    dang.o_ghi_chu.setText("ghi chú")
    dang._xong("da_goi")
    dh._dong_cuoc(3, "da_goi")
    assert dh.may[2].cuoc is None and kho.lay_buoi_goi(b)["so_cuoc"] == 1
    assert kho.cuoc_goi_cua_buoi(b)[0]["ghi_chu"] == "ghi chú"

    monkeypatch.setattr(dieu_hanh, "hoi_xac_nhan", lambda *a, **k: True)
    dh._ket_thuc_buoi()
    tk = man.tong_ket
    assert not dh.dang_dien_ra and man.currentWidget() is tk and tk.nut_mo_lai.isVisibleTo(tk)
    assert tk.s_da.so.text() == "1/1" and tk.ghi_chu.text() == "Chiến Sĩ A: ghi chú"
    tk._mo_lai()
    assert man.currentWidget() is dh and dh.dang_dien_ra
    dh.mo_may = lambda so, ma: goi.append((so, ma))
    goi = []
    q2 = kho.luu_quan_nhan({"ho_ten": "Chiến sĩ B", "don_vi_id": kho.dai_doi()["id"]}, [{"quan_he": "me", "so_dien_thoai": "0900000009"}])
    dh.lam_moi()
    assert dh.may[0].goi_y["id"] == q2 and dh.may[1].goi_y is None
    assert [dh.nut_loc[m].text() for m in ("cho", "dang", "da")] == ["Chưa gọi  1", "Đang gọi  0", "Đã gọi  1"]
    dh.ds_cho.setCurrentRow(1)                              # dòng 0 là tiêu đề nhóm
    dh._goi_tu_danh_sach()
    assert goi == [(1, q2)]
    kho.bat_dau_goi(b, 1, q2, kho.danh_ba(q2)[0]["id"])
    dh.lam_moi()
    dh.nut_loc["dang"].click()
    assert dh.ds_dang.count() == 1 and dh.ngan.currentWidget() is dh.ds_dang
    app.processEvents()
    dh._ket_thuc_buoi()                                     # còn máy đang gọi: ghi đến lúc này rồi đóng
    assert kho.lay_buoi_goi(b)["so_cuoc"] == 2 and man.currentWidget() is tk
    b2 = kho.tao_buoi_goi({"ten": "Trống", "ngay": luc.date(), "gio_bat_dau": f"{luc:%H:%M}", "phut_toan_buoi": 60,
                           "phut_moi_cuoc": 5})
    man.mo_buoi(b2)
    dh._ket_thuc_buoi()                                     # buổi trống không lưu vào sổ
    assert kho.lay_buoi_goi(b2) is None and man.currentWidget() is man.danh_sach
    cua_so.close()
