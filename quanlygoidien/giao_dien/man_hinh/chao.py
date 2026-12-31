"""Màn hình chào: biểu trưng, tên phần mềm, tên đơn vị, nút "Bắt đầu" vào Tổng quan.

Nền ngà có các vầng màu cam / xanh lá mạ trôi chậm; chữ lần lượt hiện dần; bấm Bắt đầu phát tiếng chào.
"""

from __future__ import annotations

import math
from datetime import date

from PySide6.QtCore import QPointF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from quanlygoidien import __version__
from quanlygoidien.cau_hinh import TEN_DAY_DU, TEN_PHAN_MEM
from quanlygoidien.giao_dien import bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.thanh_phan import nut
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_ngay

# (màu, bán kính theo cạnh ngắn, tâm x, tâm y, biên độ trôi, pha)
_VANG_MAU = [
    (M.CAM, 0.55, 0.12, 0.18, 0.04, 0.0),
    (M.XANH, 0.62, 0.92, 0.85, 0.05, 1.7),
    (M.XANH_VUA, 0.45, 0.85, 0.12, 0.03, 3.1),
    (M.CAM_VIEN, 0.40, 0.08, 0.92, 0.04, 4.4),
]


def _hat_nhieu(canh: int = 96) -> QImage:
    """Ô nhiễu hạt rất nhẹ phủ lên nền để xoá vệt sọc của dải màu loang."""
    import random
    r = random.Random(3)
    anh = QImage(canh, canh, QImage.Format.Format_ARGB32_Premultiplied)
    for y in range(canh):
        for x in range(canh):
            g = r.randint(0, 255)
            anh.setPixelColor(x, y, QColor(g, g, g, 9))
    return anh


class ManHinhChao(QWidget):
    bat_dau = Signal()

    def __init__(self, ten_don_vi: str, quan_so: int, la_mau: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self._pha = 0.0
        self._nhieu = _hat_nhieu()
        self._dong_ho = QTimer(self)
        self._dong_ho.timeout.connect(self._buoc)

        cot = QVBoxLayout(self)
        cot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cot.setSpacing(0)

        logo = QLabel()
        logo.setFixedSize(88, 88)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(bieu_tuong.anh("phone-call", "#FFFFFF", 44, net=1.8))
        logo.setStyleSheet(f"background: {M.CAM}; border-radius: 26px;")
        cot.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        cot.addSpacing(26)

        ten = QLabel(TEN_PHAN_MEM)
        ten.setFont(phong_tieu_de(56))
        ten.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cot.addWidget(ten)
        mo_ta = QLabel(TEN_DAY_DU)
        mo_ta.setFont(phong(17, QFont.Weight.Medium))
        mo_ta.setStyleSheet(f"color: {M.CHU_PHU};")
        mo_ta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cot.addWidget(mo_ta)
        cot.addSpacing(26)

        the_dv = QLabel(f"{ten_don_vi}   ·   {quan_so} chiến sĩ   ·   {dinh_dang_ngay(date.today())}"
                       + ("   ·   Dữ liệu mẫu" if la_mau else ""))
        the_dv.setFont(phong(14, QFont.Weight.DemiBold))
        the_dv.setStyleSheet(f"background: {M.XANH_NHAT}; color: {M.XANH_DAM}; border: 1px solid {M.XANH_VUA};"
                             " border-radius: 17px; padding: 7px 18px;")
        cot.addWidget(the_dv, 0, Qt.AlignmentFlag.AlignHCenter)
        cot.addSpacing(30)

        hang_tinh_nang = QHBoxLayout()
        hang_tinh_nang.setSpacing(14)
        self._tinh_nang = []
        for ten_bt, chu in (("users", "Quân số & người thân"), ("phone-call", "Tổ chức buổi gọi"),
                            ("timer", "Đếm giờ cuộc gọi"), ("chart-column", "Thống kê tuần, tháng")):
            o = QWidget()
            o.setObjectName("tinhNang")
            o.setStyleSheet(f"QWidget#tinhNang {{ background: {M.THE}; border: 1px solid {M.VIEN};"
                            " border-radius: 12px; }")
            h = QHBoxLayout(o)
            h.setContentsMargins(14, 10, 16, 10)
            h.setSpacing(10)
            i = QLabel()
            i.setPixmap(bieu_tuong.anh(ten_bt, M.CAM, 18))
            h.addWidget(i)
            n = QLabel(chu)
            n.setFont(phong(13.5, QFont.Weight.Medium))
            h.addWidget(n)
            hang_tinh_nang.addWidget(o)
            self._tinh_nang.append(o)
        cot.addLayout(hang_tinh_nang)
        cot.addSpacing(40)

        self.nut_bat_dau = nut("Bắt đầu", "chinh")
        self.nut_bat_dau.setIcon(bieu_tuong.icon("arrow-right", "#FFFFFF", 20))
        self.nut_bat_dau.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.nut_bat_dau.setIconSize(QSize(20, 20))
        self.nut_bat_dau.setFont(phong(17, QFont.Weight.Bold))
        self.nut_bat_dau.setMinimumSize(220, 56)
        self.nut_bat_dau.setStyleSheet("border-radius: 28px; padding: 0 30px;")
        self.nut_bat_dau.setDefault(True)
        self.nut_bat_dau.clicked.connect(self.bat_dau)
        cot.addWidget(self.nut_bat_dau, 0, Qt.AlignmentFlag.AlignHCenter)
        cot.addSpacing(14)
        goi_y = QLabel(f"Nhấn Enter để bắt đầu   ·   Chạy offline   ·   Phiên bản {__version__}")
        goi_y.setFont(phong(12))
        goi_y.setStyleSheet(f"color: {M.CHU_MO};")
        goi_y.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cot.addWidget(goi_y)

        self._xuat_hien = [logo, ten, mo_ta, the_dv, *self._tinh_nang, self.nut_bat_dau, goi_y]

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        self._dong_ho.start(40)
        hieu_ung.hien_lan_luot(self._xuat_hien, ms=420, cach=80)
        self.nut_bat_dau.setFocus()

    def hideEvent(self, e):  # noqa: N802
        self._dong_ho.stop()
        super().hideEvent(e)

    def keyPressEvent(self, e):  # noqa: N802
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.bat_dau.emit()
        else:
            super().keyPressEvent(e)

    def _buoc(self) -> None:
        self._pha += 0.012
        self.update()

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(M.NEN))
        canh = min(self.width(), self.height())
        for mau, ban_kinh, x, y, bien_do, pha in _VANG_MAU:
            tam = QPointF(
                self.width() * (x + bien_do * math.sin(self._pha + pha)),
                self.height() * (y + bien_do * math.cos(self._pha * 0.8 + pha)),
            )
            r = canh * ban_kinh
            gradient = QRadialGradient(tam, r)
            c = QColor(mau)
            c.setAlpha(46)
            gradient.setColorAt(0.0, c)
            c.setAlpha(0)
            gradient.setColorAt(1.0, c)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(gradient)
            p.drawEllipse(tam, r, r)
        p.drawTiledPixmap(self.rect(), QPixmap.fromImage(self._nhieu))
        p.end()
