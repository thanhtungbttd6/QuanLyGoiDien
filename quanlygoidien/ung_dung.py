"""Điểm khởi động ứng dụng."""

from __future__ import annotations

import argparse
import logging
import os
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication

from quanlygoidien.cau_hinh import (
    DA_DONG_GOI, MA_PHAN_MEM, TEN_DAY_DU, duong_dan_csdl, ghi_so_dang_dung, so_dang_dung, thu_muc_du_lieu,
)


def tao_app(argv: list[str] | None = None) -> QApplication:
    from quanlygoidien.giao_dien import bieu_tuong
    from quanlygoidien.giao_dien.chu_de import QSS, M, nap_phong_chu, phong

    app = QApplication.instance() or QApplication(argv or sys.argv)
    app.setApplicationName(TEN_DAY_DU)
    app.setStyle("Fusion")
    nap_phong_chu()
    app.setFont(phong(14))
    app.setStyleSheet(QSS)
    app.setWindowIcon(bieu_tuong.icon("phone-call", M.CAM, 64))
    return app


class PhienLamViec:
    """Sổ đang mở và cửa sổ chính của nó. Chuyển sổ = mở cửa sổ mới với sổ kia rồi đóng cửa sổ cũ, nên không màn nào
    còn giữ số liệu của sổ trước."""

    def __init__(self, loai: str, moi: bool = False, man_chao: bool = True):
        from quanlygoidien.du_lieu.so_mau import don_so_that
        from quanlygoidien.giao_dien import hieu_ung
        self.kho = self.cua_so = None
        cu = don_so_that()
        self._mo(loai, moi, man_chao)
        self.cua_so.showMaximized()
        if cu:
            hieu_ung.thong_bao(self.cua_so, "thong_tin", "Dữ liệu thật đã được làm trống",
                               f"Dữ liệu mẫu cũ đã cất vào thư mục sao-luu, file {cu.name}.")

    def _mo(self, loai: str, moi: bool, man_chao: bool) -> None:
        from quanlygoidien.du_lieu.so_mau import mo_so
        from quanlygoidien.giao_dien.cua_so_chinh import CuaSoChinh
        self.kho = mo_so(loai, moi)
        self.cua_so = CuaSoChinh(self.kho, man_chao=man_chao)
        # chờ xử lý xong cú bấm rồi mới bỏ cửa sổ cũ
        self.cua_so.doi_so.connect(self.doi, Qt.ConnectionType.QueuedConnection)
        ghi_so_dang_dung(loai)

    def doi(self, loai: str, moi: bool = False) -> None:
        from quanlygoidien.giao_dien import hieu_ung
        kho_cu, cu = self.kho, self.cua_so
        if moi:                 # tạo lại chính sổ đang mở: phải đóng file trước khi xoá (Windows khoá file)
            cu._nhip.stop()
            kho_cu.dong()
        self._mo(loai, moi, man_chao=False)
        if cu.isMaximized():
            self.cua_so.showMaximized()
        else:
            self.cua_so.setGeometry(cu.geometry())
            self.cua_so.show()
        cu._nhip.stop()
        cu.hide()
        cu.deleteLater()
        if not moi:
            kho_cu.dong()
        mau = loai == "mau"
        hieu_ung.thong_bao(self.cua_so, "thong_tin", "Đang xem dữ liệu mẫu" if mau else "Đã về dữ liệu thật",
                           "Tên, số đều là giả. Dữ liệu thật vẫn giữ nguyên." if mau else self.kho.ten_don_vi())

    def dong(self) -> None:
        self.kho.dong()


def _ghi_loi() -> None:
    """Bản đóng gói không có cửa sổ lệnh: ghi lỗi ra file để cán bộ gửi lại cho người cung cấp."""
    logging.basicConfig(filename=thu_muc_du_lieu() / "loi.log", level=logging.ERROR, encoding="utf-8",
                        format="%(asctime)s %(message)s")
    sys.excepthook = lambda kieu, loi, vet: logging.error("Lỗi", exc_info=(kieu, loi, vet))
    if sys.platform == "win32":     # thanh tác vụ hiện đúng biểu tượng của phần mềm
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(MA_PHAN_MEM)


def chay(argv: list[str] | None = None) -> int:
    ts = argparse.ArgumentParser(prog="python -m quanlygoidien", description=TEN_DAY_DU)
    ts.add_argument("--du-lieu-mau", action="store_true", help="mở sổ mẫu (tên, số giả), tách riêng với sổ thật")
    ts.add_argument("--du-lieu-mau-moi", action="store_true", help="tạo lại sổ mẫu từ đầu rồi mở")
    ts.add_argument("--so-moi", action="store_true",
                    help="cất sổ thật đang dùng vào thư mục sao-luu rồi mở sổ thật trống")
    ts.add_argument("--bo-man-chao", action="store_true", help="vào thẳng Tổng quan")
    ts.add_argument("--thu-kich-hoat", action="store_true", help="hỏi license key như bản gửi khách")
    tham_so, con_lai = ts.parse_known_args(argv)

    if DA_DONG_GOI:
        _ghi_loi()
    app = tao_app([sys.argv[0], *con_lai])
    if DA_DONG_GOI or tham_so.thu_kich_hoat:
        from quanlygoidien.kich_hoat import duoc_phep_chay
        if not duoc_phep_chay():
            return 0
    if tham_so.so_moi:
        from quanlygoidien.du_lieu import sao_luu
        cu = sao_luu.cat_so_cu(duong_dan_csdl())
        if cu:
            print(f"Sổ cũ đã cất vào {cu}")
    mau = tham_so.du_lieu_mau or tham_so.du_lieu_mau_moi
    phien = PhienLamViec("that" if tham_so.so_moi else "mau" if mau else so_dang_dung(), tham_so.du_lieu_mau_moi,
                         not tham_so.bo_man_chao)
    if os.environ.get("QLGD_TU_THOAT_SAU_MS"):  # chạy thử bản đóng gói: mở xong tự đóng
        QTimer.singleShot(int(os.environ["QLGD_TU_THOAT_SAU_MS"]), app.quit)
    ma = app.exec()
    phien.dong()
    return ma
