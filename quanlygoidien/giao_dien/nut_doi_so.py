"""Nút chuyển giữa dữ liệu thật và dữ liệu mẫu, nằm cuối thanh bên. Đang xem dữ liệu mẫu thì nút tô cam cho dễ nhận."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QSizePolicy

from quanlygoidien.giao_dien import bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong


class NutDoiSo(QAbstractButton):
    CAO = 56

    def __init__(self, la_mau: bool, parent=None):
        super().__init__(parent)
        self.setText("Dữ liệu mẫu" if la_mau else "Dữ liệu thật")
        self._phu = "Bấm để về dữ liệu thật" if la_mau else "Bấm để xem dữ liệu mẫu"
        self.setToolTip("Đang xem tên, số giả để trưng bày. Dữ liệu thật vẫn giữ nguyên." if la_mau
                        else "Dữ liệu mẫu tách riêng, không ảnh hưởng dữ liệu thật.")
        self.setAccessibleName(f"{self.text()}. {self._phu}")
        self._nen, self._nen_re, self._vien, self._mau = (
            (M.CAM_NHAT, M.CAM_NHAT, M.CAM, M.CAM_DAM) if la_mau else (M.THE, M.CAM_NHAT_2, M.XANH_VUA, M.XANH_DAM))
        self._anh = bieu_tuong.anh("database", self._mau, 20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(self.CAO)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(200, self.CAO)

    def enterEvent(self, e):  # noqa: N802
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(self._vien), 2 if self.hasFocus() else 1))
        p.setBrush(QColor(self._nen_re if self.underMouse() else self._nen))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        p.drawPixmap(14, (self.height() - 20) // 2, self._anh)
        p.setPen(QColor(self._mau))
        p.setFont(phong(13.5, QFont.Weight.Bold))
        p.drawText(QRectF(46, 9, self.width() - 52, 20), Qt.AlignmentFlag.AlignVCenter, self.text())
        p.setPen(QColor(M.CHU_PHU))
        p.setFont(phong(12))
        p.drawText(QRectF(46, 28, self.width() - 52, 18), Qt.AlignmentFlag.AlignVCenter, self._phu)
        p.end()
