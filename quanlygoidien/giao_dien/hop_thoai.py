"""Hộp thoại kiểu thẻ nổi: nền cửa sổ tối nhẹ, thẻ trắng bo góc có bóng, hiện dần + phóng nhẹ, Esc để đóng.

``HopThoai``: lớp nền (thêm nội dung vào ``self.than``, nút vào ``self.chan``).
``hoi_xac_nhan(...)``, ``bao_loi(...)``: hộp thoại có sẵn.
"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from quanlygoidien.giao_dien import am_thanh, bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.thanh_phan import nut


class _LopPhu(QWidget):
    """Lớp tối mờ phủ cửa sổ chính khi hộp thoại mở."""

    def __init__(self, cua_so: QWidget):
        super().__init__(cua_so)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setGeometry(cua_so.rect())
        self.setStyleSheet("background: rgba(31, 30, 27, 70);")
        self.show()
        self.raise_()


class HopThoai(QDialog):
    def __init__(self, cha: QWidget | None, tieu_de: str, ten_bieu_tuong: str = "info", tong: str = "cam",
                 rong: int = 520):
        super().__init__(cha)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setWindowTitle(tieu_de)
        ngoai = QVBoxLayout(self)
        ngoai.setContentsMargins(28, 28, 28, 28)  # chỗ cho bóng
        self.the = QFrame()
        self.the.setObjectName("theHopThoai")
        self.the.setStyleSheet(f"QFrame#theHopThoai {{ background: {M.THE}; border: 1px solid {M.VIEN};"
                               " border-radius: 14px; }")
        bong = QGraphicsDropShadowEffect(self.the)
        bong.setBlurRadius(42)
        bong.setOffset(0, 10)
        bong.setColor(QColor(31, 30, 27, 60))
        self.the.setGraphicsEffect(bong)
        self.the.setMinimumWidth(rong)
        ngoai.addWidget(self.the)

        cot = QVBoxLayout(self.the)
        cot.setContentsMargins(24, 20, 24, 20)
        cot.setSpacing(16)
        dau = QHBoxLayout()
        dau.setSpacing(12)
        nen, mau = {"cam": (M.CAM_NHAT, M.CAM_DAM), "xanh": (M.XANH_NHAT, M.XANH_DAM),
                    "do": (M.DO_NHAT, M.DO), "ho_phach": (M.HO_PHACH_NHAT, M.HO_PHACH)}[tong]
        chip = QLabel()
        chip.setFixedSize(40, 40)
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chip.setPixmap(bieu_tuong.anh(ten_bieu_tuong, mau, 20))
        chip.setStyleSheet(f"background: {nen}; border-radius: 12px; border: none;")
        dau.addWidget(chip)
        tieu = QLabel(tieu_de)
        tieu.setFont(phong_tieu_de(21))
        tieu.setStyleSheet("border: none;")
        dau.addWidget(tieu, 1)
        dong = QPushButton()
        dong.setProperty("kieu", "bieu_tuong")
        dong.setIcon(bieu_tuong.icon("x", M.CHU_PHU, 18, mau_re=M.CAM_DAM))
        dong.setFixedSize(34, 34)
        dong.setCursor(Qt.CursorShape.PointingHandCursor)
        dong.setToolTip("Đóng (Esc)")
        dong.clicked.connect(self.reject)
        dau.addWidget(dong, 0, Qt.AlignmentFlag.AlignTop)
        cot.addLayout(dau)
        self._dau_keo = chip.parentWidget()

        self.than = QVBoxLayout()
        self.than.setSpacing(12)
        cot.addLayout(self.than, 1)
        self.chan = QHBoxLayout()
        self.chan.setSpacing(8)
        self.chan.addStretch(1)
        cot.addLayout(self.chan)
        self._lop_phu: _LopPhu | None = None
        self._keo_tu = None

    def them_nut(self, b: QPushButton) -> QPushButton:
        self.chan.addWidget(b)
        return b

    # kéo hộp thoại bằng vùng tiêu đề
    def mousePressEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and e.position().y() < 90:
            self._keo_tu = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):  # noqa: N802
        if self._keo_tu is not None:
            self.move(e.globalPosition().toPoint() - self._keo_tu)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):  # noqa: N802
        self._keo_tu = None
        super().mouseReleaseEvent(e)

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        cha = self.parentWidget()
        if cha is not None and self._lop_phu is None:
            self._lop_phu = _LopPhu(cha.window())
            cha_tam = cha.window().frameGeometry().center()
            self.adjustSize()
            self.move(cha_tam - self.rect().center())
        am_thanh.phat("mo")
        self.setWindowOpacity(0.0)
        ha = QPropertyAnimation(self, b"windowOpacity", self)
        ha.setDuration(200)
        ha.setStartValue(0.0)
        ha.setEndValue(1.0)
        ha.setEasingCurve(QEasingCurve.Type.OutCubic)
        ha.start()
        self._ha = ha

    def done(self, ket_qua: int) -> None:  # noqa: D401 – gỡ lớp phủ khi đóng
        if self._lop_phu is not None:
            self._lop_phu.hide()
            self._lop_phu.deleteLater()
            self._lop_phu = None
        super().done(ket_qua)


def _hop_thoai_chu(cha, tieu_de, noi_dung, ten_bt, tong) -> HopThoai:
    hop = HopThoai(cha, tieu_de, ten_bt, tong, rong=440)
    nhan = QLabel(noi_dung)
    nhan.setWordWrap(True)
    nhan.setFont(phong(14))
    nhan.setStyleSheet(f"color: {M.CHU_PHU}; border: none;")
    nhan.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    hop.than.addWidget(nhan)
    return hop


def hoi_xac_nhan(cha: QWidget | None, tieu_de: str, noi_dung: str, chu_dong_y: str = "Đồng ý",
                 nguy_hiem: bool = False) -> bool:
    hop = _hop_thoai_chu(cha, tieu_de, noi_dung, "triangle-alert" if nguy_hiem else "info",
                         "do" if nguy_hiem else "cam")
    hop.them_nut(nut("Huỷ", "nhe")).clicked.connect(hop.reject)
    dong_y = hop.them_nut(nut(chu_dong_y, "nguy_hiem" if nguy_hiem else "chinh"))
    dong_y.clicked.connect(hop.accept)
    dong_y.setDefault(True)
    if nguy_hiem:
        am_thanh.phat("canh_bao")
    return hop.exec() == QDialog.DialogCode.Accepted


def bao_loi(cha: QWidget | None, tieu_de: str, noi_dung: str) -> None:
    am_thanh.phat("loi")
    hop = _hop_thoai_chu(cha, tieu_de, noi_dung, "circle-alert", "do")
    b = hop.them_nut(nut("Đã hiểu", "chinh"))
    b.clicked.connect(hop.accept)
    b.setDefault(True)
    hop.exec()


def nhan_tieu_de_truong(chu: str) -> QLabel:
    """Nhãn tên trường trong biểu mẫu hộp thoại."""
    n = QLabel(chu)
    n.setFont(phong(12.5, QFont.Weight.DemiBold))
    n.setStyleSheet(f"color: {M.CHU_PHU}; border: none;")
    return n
