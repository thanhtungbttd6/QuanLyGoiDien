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
    tham_so, con_lai = ts.parse_known_args(argv)  # noqa: F841 – chỗ cho tham số --du-lieu-mau ở bước 2

    app = tao_app([sys.argv[0], *con_lai])
    from quanlygoidien.du_lieu.kho import Kho
    from quanlygoidien.giao_dien.cua_so_chinh import CuaSoChinh

    kho = Kho(duong_dan_csdl())
    cua_so = CuaSoChinh(kho)
    cua_so.showMaximized()
    if os.environ.get("QLGD_TU_THOAT_SAU_MS"):  # chạy thử bản đóng gói: mở xong tự đóng
        from PySide6.QtCore import QTimer
        QTimer.singleShot(int(os.environ["QLGD_TU_THOAT_SAU_MS"]), app.quit)
    ma = app.exec()
    kho.dong()
    return ma
