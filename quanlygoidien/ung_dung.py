"""Điểm khởi động ứng dụng."""

from __future__ import annotations

import argparse
import os
import sys

from PySide6.QtWidgets import QApplication

from quanlygoidien.cau_hinh import TEN_DAY_DU, duong_dan_csdl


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


def chay(argv: list[str] | None = None) -> int:
    ts = argparse.ArgumentParser(prog="python -m quanlygoidien", description=TEN_DAY_DU + " (offline)")
    ts.add_argument("--du-lieu-mau", action="store_true", help="nạp dữ liệu mẫu (tên, số giả) nếu CSDL đang trống")
    ts.add_argument("--du-lieu-mau-moi", action="store_true",
                    help="cất sổ đang dùng vào thư mục sao-luu rồi mở sổ mới với dữ liệu mẫu")
    ts.add_argument("--bo-man-chao", action="store_true", help="vào thẳng Tổng quan")
    tham_so, con_lai = ts.parse_known_args(argv)

    app = tao_app([sys.argv[0], *con_lai])
    from quanlygoidien.du_lieu.kho import Kho
    from quanlygoidien.giao_dien.cua_so_chinh import CuaSoChinh

    if tham_so.du_lieu_mau_moi:
        from quanlygoidien.du_lieu import sao_luu
        cu = sao_luu.cat_so_cu(duong_dan_csdl())
        if cu:
            print(f"Sổ cũ đã cất vào {cu}")
    kho = Kho(duong_dan_csdl())
    if tham_so.du_lieu_mau or tham_so.du_lieu_mau_moi:
        from quanlygoidien.du_lieu import du_lieu_mau
        du_lieu_mau.nap(kho)
    cua_so = CuaSoChinh(kho, man_chao=not tham_so.bo_man_chao)
    cua_so.showMaximized()
    if os.environ.get("QLGD_TU_THOAT_SAU_MS"):  # chạy thử bản đóng gói: mở xong tự đóng
        from PySide6.QtCore import QTimer
        QTimer.singleShot(int(os.environ["QLGD_TU_THOAT_SAU_MS"]), app.quit)
    ma = app.exec()
    kho.dong()
    return ma
