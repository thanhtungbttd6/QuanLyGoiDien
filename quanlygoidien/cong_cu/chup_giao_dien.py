"""Chụp ảnh mọi màn hình (dữ liệu mẫu) vào ``anh-giao-dien/`` để xem lại giao diện; chạy được trên máy không màn hình.

    python -m quanlygoidien.cong_cu.chup_giao_dien [thư_mục_ra]
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path


def _cho(ms: int) -> None:
    """Chờ cho hoạt ảnh chạy xong."""
    from PySide6.QtWidgets import QApplication
    het = time.monotonic() + ms / 1000
    while time.monotonic() < het:
        QApplication.processEvents()
        time.sleep(0.01)


def _chup_kem_hop_thoai(cua_so, hop, duong_dan: Path) -> None:
    """Ảnh cửa sổ có lớp phủ + hộp thoại đặt giữa (hộp thoại là cửa sổ riêng nên ghép tay)."""
    from PySide6.QtGui import QPainter
    hop.show()
    _cho(350)
    nen = cua_so.grab()
    anh_hop = hop.grab()
    p = QPainter(nen)
    p.drawPixmap((nen.width() - anh_hop.width()) // 2, (nen.height() - anh_hop.height()) // 2, anh_hop)
    p.end()
    nen.save(str(duong_dan))
    hop.reject()
    _cho(50)


def _tao_file_excel_mau(duong_dan: Path) -> None:
    """File "lộn xộn" như cán bộ hay có: tiêu đề ở dòng 3, cột đảo, viết tắt, thiếu số 0, có dòng trùng / lỗi."""
    from openpyxl import Workbook
    so = Workbook()
    t = so.active
    t.title = "DS b2"
    t["A1"] = "DANH SÁCH QUÂN NHÂN TRUNG ĐỘI 2"
    t.append([])
    t.append(["TT", "Họ tên", "CB", "CV", "Đơn vị", "SĐT mẹ", "SĐT bố", "Quê"])
    t.append([1, "trần  văn hùng", "B2", "cs", "a1 b2", 912345671, "0987 654 321", "Nam Định"])
    t.append([2, "Lê Quang Huy", "Binh nhất", "cs", "a2/b2", "0912.345.672", None, "Hà Nam"])
    t.append([3, "Phạm Đức Long", "h2", "at", "a3 b2", "0912345673", None, "Thái Bình"])
    t.append([4, "Đỗ Minh Khang", "B1", "cs", "b9", "0912345674", None, "Ninh Bình"])
    t.append([5, "Lê Quang Huy", "B2", "cs", "a2 b2", "0912345675", None, "Hà Nam"])
    t.append([6, "Vũ Tiến Đạt", "Tân binh", "cs", "a1", "12345", None, "Hải Dương"])
    so.save(duong_dan)


def _chup_thong_ke(cua_so, kho, ra: Path) -> None:
    """Cả trang thống kê (kể cả phần phải cuộn) ở vài bộ lọc."""
    cua_so.mo("thong_ke")
    man = cua_so.man_hinh["thong_ke"]
    trung_doi = next(d["id"] for d in kho.cay_don_vi() if d["cap"] == "trung_doi")
    for ten, loai, dv in (("tuan", "tuan", None), ("buoi", "buoi", None), ("thang-b1", "thang", trung_doi),
                          ("tat-ca", "tat_ca", None)):
        man.loai.nut[loai].click()
        man.o_don_vi.setCurrentIndex(max(0, man.o_don_vi.findData(dv)))
        _cho(600)
        man.than.parentWidget().grab().save(str(ra / f"40-thong-ke-{ten}.png"))


def _chup_buoi_goi(cua_so, kho, ra: Path) -> None:
    """Buổi đang diễn ra với đủ trạng thái máy: rảnh, đang gọi, sắp hết giờ, hết giờ, bấm giờ."""
    from datetime import datetime, timedelta

    from quanlygoidien.giao_dien.man_hinh.buoi_goi import HopThoaiBuoiGoi
    from quanlygoidien.giao_dien.man_hinh.hop_thoai_chon_goi import HopThoaiChonGoi
    from quanlygoidien.giao_dien.man_hinh.hop_thoai_goi import HopThoaiDangGoi
    _cho(3600)   # chờ thông báo trước tự ẩn
    _chup_kem_hop_thoai(cua_so, HopThoaiBuoiGoi(cua_so, kho), ra / "30-tao-buoi.png")
    from quanlygoidien.nghiep_vu.buoi_goi import goi_y_ten
    luc = datetime.now()
    dau = luc - timedelta(minutes=25)
    buoi = kho.tao_buoi_goi({"ten": goi_y_ten(luc), "ngay": dau.date(), "gio_bat_dau": f"{dau:%H:%M}",
                             "phut_toan_buoi": 60, "phut_moi_cuoc": 5})
    man = cua_so.man_hinh["buoi_goi"]
    man.mo_buoi(kho.buoi_truoc()["id"])
    cua_so.mo("buoi_goi")
    _cho(500)
    cua_so.grab().save(str(ra / "39-tong-ket.png"))
    from quanlygoidien.giao_dien.man_hinh.xuat_bao_cao import HopThoaiXuatBaoCao
    from quanlygoidien.nghiep_vu.thong_ke_ky import ky_buoi
    _chup_kem_hop_thoai(cua_so, HopThoaiXuatBaoCao(cua_so, kho, ky_buoi(kho.buoi_truoc())), ra / "53-xuat-bao-cao.png")
    man.mo_buoi(buoi)
    cua_so.mo("buoi_goi")
    _cho(500)
    cua_so.grab().save(str(ra / "31-buoi-moi.png"))
    kho.dat_so_may(buoi, 6)
    ds = [q for q in kho.theo_doi_buoi(buoi) if q["so_nguoi_than"]]
    for i, q in enumerate(ds[2:8] + ds[-4:]):
        bat_dau = luc - timedelta(minutes=24 - 2 * i)
        c = kho.bat_dau_goi(buoi, 1 + i % 5, q["id"], kho.danh_ba(q["id"])[0]["id"], luc=bat_dau)
        kho.ket_thuc_goi(c, "da_goi" if i != 4 else "khong_nghe_may", luc=bat_dau + timedelta(seconds=150 + 17 * i))
    for may, q, giay, che_do in ((1, ds[12], 95, "dem_nguoc"), (2, ds[13], 280, "dem_nguoc"),
                                 (3, ds[14], 316, "dem_nguoc"), (4, ds[15], 402, "bam_gio")):
        kho.bat_dau_goi(buoi, may, q["id"], kho.danh_ba(q["id"])[0]["id"], che_do, 300, luc - timedelta(seconds=giay))
    man.lam_moi()
    _cho(500)
    cua_so.grab().save(str(ra / "38-het-gio.png"))
    _cho(3400)
    cua_so.grab().save(str(ra / "32-dieu-hanh.png"))
    for ma in ("dang", "da"):
        man.dieu_hanh.nut_loc[ma].click()
        _cho(80)
        cua_so.grab().save(str(ra / f"33-loc-{ma}.png"))
    b = kho.lay_buoi_goi(buoi)
    _chup_kem_hop_thoai(cua_so, HopThoaiChonGoi(cua_so, kho, b, 5, ds[0]["id"]), ra / "34-chon-goi.png")
    hop = HopThoaiChonGoi(cua_so, kho, b, 5, ds[0]["id"])
    hop.nut_them.click()
    _chup_kem_hop_thoai(cua_so, hop, ra / "35-them-nguoi-than.png")
    _chup_kem_hop_thoai(cua_so, HopThoaiDangGoi(cua_so, kho, kho.cuoc_dang_goi(buoi)[1]), ra / "36-dang-goi.png")
    for ma in ("tong_quan", "lich_su"):         # thẻ cam báo buổi đang diễn ra
        cua_so.mo(ma)
        _cho(900)
        cua_so.grab().save(str(ra / f"50-the-cam-{ma}.png"))
    from quanlygoidien.giao_dien.man_hinh.buoi_dang_chay import HopThoaiTatPhanMem
    _chup_kem_hop_thoai(cua_so, HopThoaiTatPhanMem(cua_so, kho.lay_buoi_goi(buoi), len(kho.cuoc_dang_goi(buoi))),
                        ra / "51-tat-phan-mem.png")
    cua_so.mo("buoi_goi")
    cua_so.resize(1366, 740)
    kho.dat_so_may(buoi, 8)
    man.lam_moi()
    _cho(300)
    cua_so.grab().save(str(ra / "37-tam-may-1366.png"))


def _chup_so_mau_va_license(kho, tam: Path, ra: Path) -> None:
    from datetime import date

    from quanlygoidien.cong_cu import cap_license
    from quanlygoidien.du_lieu.kho import Kho
    from quanlygoidien.giao_dien.cua_so_chinh import CuaSoChinh
    from quanlygoidien.giao_dien.man_hinh.nhap_license import CuaSoKichHoat
    uuid = "4C4C4544-0051-3510-8052-B4C04F4A3732"
    kich_hoat, cap = CuaSoKichHoat(uuid, lambda _k: False, lambda _k: None), cap_license.tao_cua_so(tam, b"1" * 32)
    kich_hoat.o_key.setPlainText("ABC")
    kich_hoat.kich_hoat()
    cap.o_uuid.setText(uuid)
    cap.o_khach.setText("Đại đội 5")
    cap.b_tao.click()
    for w, ten in ((kich_hoat, "61-kich-hoat"), (cap, "62-cap-license")):
        w.show()
        _cho(200)
        w.grab().save(str(ra / f"{ten}.png"))
        w.close()
    kho.huy_buoi(kho.buoi_dang_dien_ra()["id"])
    kho.dat_thong_tin("so_mau_ngay", date.today().isoformat())
    w = CuaSoChinh(kho, man_chao=False)
    w.resize(1440, 900)
    w.show()
    for ma in ("tong_quan", "cai_dat"):
        w.mo(ma)
        _cho(900)
        w.grab().save(str(ra / f"60-du-lieu-mau-{ma}.png"))
    w.close()
    trong = Kho(Path(tempfile.mkdtemp()) / "trong.db")      # sổ thật của khách lúc mới cài
    w = CuaSoChinh(trong, man_chao=False)
    w.resize(1440, 900)
    w.show()
    for ma in w.man_hinh:
        w.mo(ma)
        _cho(900)
        w.grab().save(str(ra / f"63-du-lieu-that-trong-{ma}.png"))


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QLGD_TAT_AM_THANH"] = "1"
    thu_muc_ra = Path(argv[0] if argv else "anh-giao-dien")
    thu_muc_ra.mkdir(parents=True, exist_ok=True)
    tam = Path(tempfile.mkdtemp())
    os.environ.setdefault("QLGD_THU_MUC_DU_LIEU", str(tam))

    from quanlygoidien.ung_dung import tao_app
    tao_app([sys.argv[0]])

    from quanlygoidien.du_lieu import du_lieu_mau
    from quanlygoidien.du_lieu.kho import Kho
    from quanlygoidien.giao_dien import hieu_ung
    from quanlygoidien.giao_dien.cua_so_chinh import PHAN_HE, CuaSoChinh
    from quanlygoidien.giao_dien.hop_thoai import HopThoai, _hop_thoai_chu
    from quanlygoidien.giao_dien.man_hinh.hop_thoai_quan_nhan import HopThoaiQuanNhan
    from quanlygoidien.giao_dien.man_hinh.nhap_excel import HopThoaiNhapExcel
    from quanlygoidien.giao_dien.thanh_phan import nut

    kho = Kho(tam / "chup.db")
    du_lieu_mau.nap(kho)
    cua_so = CuaSoChinh(kho)
    cua_so.resize(1440, 900)
    cua_so.show()
    _cho(1400)
    cua_so.grab().save(str(thu_muc_ra / "00-chao.png"))
    cua_so.vao_phan_mem()
    _cho(500)
    for so, (ma, *_rest) in enumerate(PHAN_HE, start=1):
        cua_so.mo(ma)
        _cho(900)
        cua_so.grab().save(str(thu_muc_ra / f"{so:02d}-{ma}.png"))

    cua_so.mo("lich_su")
    for dong in (0, 1):
        cua_so.man_hinh["lich_su"].ds.setCurrentRow(dong)
        _cho(700)
        cua_so.grab().save(str(thu_muc_ra / f"45-lich-su-{dong}.png"))
    qn = cua_so.man_hinh["quan_nhan"]
    cua_so.mo("quan_nhan")
    _cho(600)
    hieu_ung.thong_bao(qn, "thanh_cong", "Đã nhập 4 quân nhân", "Bỏ qua 2 dòng trùng hoặc lỗi.", am=False)
    _cho(500)
    cua_so.grab().save(str(thu_muc_ra / "20-thong-bao.png"))
    _chup_kem_hop_thoai(cua_so, HopThoaiQuanNhan(qn, kho, qn._ds[5]["id"]), thu_muc_ra / "21-ho-so.png")
    hop = _hop_thoai_chu(qn, "Xoá hồ sơ Nguyễn Văn An?", "Hồ sơ và 2 số người thân sẽ bị xoá khỏi sổ. "
                         "Không hoàn tác được.", "triangle-alert", "do")
    hop.them_nut(nut("Huỷ", "nhe"))
    hop.them_nut(nut("Xoá hồ sơ", "nguy_hiem"))
    _chup_kem_hop_thoai(cua_so, hop, thu_muc_ra / "22-xac-nhan.png")
    tep = tam / "ds-b2.xlsx"
    _tao_file_excel_mau(tep)
    _chup_kem_hop_thoai(cua_so, HopThoaiNhapExcel(qn, kho, tep), thu_muc_ra / "23-nhap-excel.png")
    assert isinstance(hop, HopThoai)
    _chup_thong_ke(cua_so, kho, thu_muc_ra)
    _chup_buoi_goi(cua_so, kho, thu_muc_ra)
    cua_so.mo("lich_su")
    cua_so.man_hinh["lich_su"].ds.setCurrentRow(1)
    _cho(700)
    cua_so.grab().save(str(thu_muc_ra / "52-lich-su-1366.png"))
    _chup_so_mau_va_license(kho, tam, thu_muc_ra)
    print(f"Đã lưu ảnh vào {thu_muc_ra.resolve()}")
    kho.dong()
    return 0


if __name__ == "__main__":
    sys.exit(main())
