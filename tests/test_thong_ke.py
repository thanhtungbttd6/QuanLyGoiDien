"""Thống kê theo kỳ: chọn kỳ, gộp số liệu, so đơn vị, xếp nhóm; màn Thống kê khớp số trong CSDL."""

from datetime import date, datetime, timedelta

from quanlygoidien.nghiep_vu import thong_ke_ky as tk

T2 = date(2026, 12, 21)


def _c(qn, ngay, giay=300, dv=1, buoi=None, qh="me", kq="da_goi", con=True):
    return tk.Cuoc(qn, dv, buoi, ngay, giay, qh, kq, con)


def test_cac_ky():
    cuoc = [_c(1, date(2026, 12, 6), buoi=1), _c(1, date(2026, 12, 22), buoi=3), _c(1, T2, kq="khong_nghe_may", buoi=2)]
    buoi = [{"id": i, "ten": f"B{i}", "ngay": n} for i, n in ((1, "2026-12-06"), (2, "2026-12-21"), (3, "2026-12-22"))]
    tuan = tk.cac_ky("tuan", cuoc, buoi, date(2026, 12, 23))
    assert [k.tu.day for k in tuan] == [30, 7, 14, 21]           # liền mạch, kể cả tuần không gọi
    assert [k.buoi_id for k in tk.cac_ky("buoi", cuoc, buoi, T2)] == [1, 3]   # bỏ buổi không có cuộc đã gọi
    assert [k.nhan for k in tk.cac_ky("thang", cuoc, buoi, date(2027, 1, 2))] == ["Tháng 12/2026", "Tháng 1/2027"]
    assert len(tk.cac_ky("tuan", [], [], T2)) == 1 and tk.cac_ky("buoi", [], [], T2) == []


def test_tom_tat_va_theo_ky():
    cuoc = [_c(1, T2, 100), _c(1, T2, 200), _c(2, T2, 300, con=False), _c(3, T2, 0, kq="khong_nghe_may")]
    s = tk.tom_tat(cuoc, 4)
    assert (s.duoc_goi, s.so_nguoi, s.chua_goi, s.so_cuoc, s.tong_giay, s.khong_nghe) == (1, 2, 3, 3, 600, 1)
    assert s.ti_le == 0.25 and s.binh_quan_giay == 200
    ds = tk.theo_ky(cuoc + [_c(1, T2 - timedelta(days=1), 60)], [tk.ky_tuan(T2 - timedelta(days=7)), tk.ky_tuan(T2)], 4)
    assert [t.so_cuoc for _k, t in ds] == [1, 3]                 # Chủ nhật thuộc tuần trước


def test_nhan_dinh():
    ky, chu = tk.ky_tuan(T2), lambda *a: tk.nhan_dinh(*a, T2)  # noqa: E731
    assert chu(ky, tk.TomTat(35, 35), []) == "Cả 35 đồng chí đều đã gọi về nhà trong tuần này."
    s = tk.TomTat(35, 32)
    assert chu(ky, s, [("b1", 1), ("b2", 2)]) == "Còn 3/35 đồng chí chưa gọi về nhà trong tuần này, nhiều nhất ở b2 (2 đồng chí)."
    assert chu(tk.ky_tuan(T2 - timedelta(days=7)), s, [("b1", 1), ("b2", 1)]).endswith("trong tuần đó.")


def test_theo_nguoi_xep_nhom():
    qn = [{"id": i, "ho_ten": str(i), "ky_hieu_don_vi": "a1", "don_vi_id": 1, "lan_goi_cuoi": None} for i in range(4)]
    cuoc = [_c(1, T2)] + [_c(2, T2)] * 3 + [_c(3, T2)] * 6       # bình quân 2,5
    ds = tk.theo_nguoi(qn, cuoc)
    assert [n.nhom for n in ds] == ["chua", "it", "vua", "nhieu"]


def test_dong_don_vi(kho):
    c = kho.dai_doi()["id"]
    b1 = kho.them_don_vi("Trung đội 1", "b1", "trung_doi", c)
    a1, a2 = (kho.them_don_vi(f"Tiểu đội {i}", f"a{i}", "tieu_doi", b1) for i in (1, 2))
    kho.luu_quan_nhan({"ho_ten": "bt", "don_vi_id": b1})
    cay = kho.cay_don_vi()
    assert [(d.id, d.don_vi) for d in tk.dong_don_vi(cay, None)] == [(b1, {b1, a1, a2})]
    assert [(d.ten, d.don_vi) for d in tk.dong_don_vi(cay, b1)] == [
        ("Trực thuộc b1", {b1}), ("Tiểu đội 1", {a1}), ("Tiểu đội 2", {a2})]
    assert [d.dang_chon for d in tk.dong_don_vi(cay, a2)] == [False, False, True]   # so với tiểu đội cùng cấp


def test_man_thong_ke(kho):
    from quanlygoidien.ung_dung import tao_app
    app = tao_app(["kiem-thu"])
    from quanlygoidien.du_lieu import du_lieu_mau
    from quanlygoidien.giao_dien.man_hinh.thong_ke import ManHinhThongKe
    man = ManHinhThongKe(kho)
    man.resize(1100, 800)
    man.show()
    man.lam_moi()                                                 # sổ trống không lỗi
    man.loai.nut["buoi"].click()
    assert man.noi_dung.isHidden() and not man.trong.isHidden()

    du_lieu_mau.nap(kho, date.today())
    man.lam_moi()
    app.processEvents()
    chien_si = len(kho.danh_sach_quan_nhan(chi_chien_si=True))
    man.loai.nut["buoi"].click()
    buoi = kho.buoi_goi_gan_day(1)[0]
    assert man.s_nguoi.so.text() == f"{buoi['so_nguoi']}/{chien_si}"
    assert man.s_cuoc.so.text() == str(buoi["so_cuoc"])
    tong = kho._kn.execute("SELECT COUNT(*) FROM cuoc_goi WHERE ket_qua = 'da_goi'").fetchone()[0]
    man.loai.nut["tat_ca"].click()
    assert man.s_cuoc.so.text() == str(tong)
    assert sum(m.toi_da for m in man.b_don_vi.muc) == chien_si == sum(m.gia_tri for m in man.b_don_vi.muc)
    assert man.nhan_dinh.text() == "Cả 35 đồng chí đều đã gọi về nhà từ khi dùng sổ."
    assert man.nhom.dang() == "tat_ca" and man.bang.rowCount() == 35     # không ai chưa gọi: hiện mọi người
    assert [m.gia_tri for m in man.b_cot.muc] == [b["so_nguoi"] for b in kho.buoi_goi_gan_day(5)[::-1]]

    man.b_cot.bam.emit(0)                                         # bấm cột → xem đúng buổi đó
    assert man.loai.dang() == "buoi" and man._ky_dang().buoi_id == kho.buoi_goi_gan_day(5)[-1]["id"]
    assert man.nhom.dang() == "chua" and man.bang.rowCount() == 35 - 24 and man.nhan_dinh.text().startswith("Còn 11/35")
    ma = next(m.ma for m in man.b_don_vi.muc if m.nhan == "Trung đội 2")
    man.b_don_vi.bam.emit(ma)
    assert man.o_don_vi.currentData() == ma and man.s_nguoi.so.text().endswith("/10")
    for b in man.nhom.nut.values():
        b.click()
    app.processEvents()
    man.close()


def test_cuoc_dang_goi_khong_tinh(kho):
    q = kho.luu_quan_nhan({"ho_ten": "A", "don_vi_id": kho.dai_doi()["id"]}, [{"quan_he": "me", "so_dien_thoai": "0900000001"}])
    b = kho.tao_buoi_goi({"ten": "T", "ngay": T2, "gio_bat_dau": "19:00", "phut_toan_buoi": 60, "phut_moi_cuoc": 5})
    kho.dat_so_may(b, 1)
    luc = datetime(2026, 12, 21, 19, 0)
    c = kho.bat_dau_goi(b, 1, q, kho.danh_ba(q)[0]["id"], luc=luc)
    assert kho.cuoc_goi_thong_ke() == []
    kho.ket_thuc_goi(c, luc=luc + timedelta(seconds=90))
    assert [(x.giay, x.ngay, x.buoi_id) for x in kho.cuoc_goi_thong_ke()] == [(90, T2, b)]
