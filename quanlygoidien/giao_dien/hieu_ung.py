"""Hiệu ứng động dùng chung: hiện dần, đếm số, thông báo nổi (toast). Ngắn, nhẹ: 150–350 ms."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import (
    QAbstractAnimation, QEasingCurve, QParallelAnimationGroup, QPoint, QPropertyAnimation, Qt, QTimer,
    QVariantAnimation,
)
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from quanlygoidien.giao_dien import am_thanh, bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong

# giữ tham chiếu để hoạt ảnh không bị thu gom giữa chừng
_dang_chay: set[QAbstractAnimation] = set()


def _giu(hoat_anh: QAbstractAnimation) -> QAbstractAnimation:
    _dang_chay.add(hoat_anh)
    hoat_anh.finished.connect(lambda: _dang_chay.discard(hoat_anh))
    return hoat_anh


def hien_dan(w: QWidget, ms: int = 260, tre: int = 0) -> None:
    """Widget hiện dần từ trong suốt. Xong thì gỡ hiệu ứng (tránh làm chậm vẽ lại)."""
    hieu_ung = QGraphicsOpacityEffect(w)
    hieu_ung.setOpacity(0.0)
    w.setGraphicsEffect(hieu_ung)
    ha = QPropertyAnimation(hieu_ung, b"opacity")
    ha.setDuration(ms)
    ha.setStartValue(0.0)
    ha.setEndValue(1.0)
    ha.setEasingCurve(QEasingCurve.Type.OutCubic)

    def xong():
        if w.graphicsEffect() is hieu_ung:
            w.setGraphicsEffect(None)

    ha.finished.connect(xong)
    _giu(ha)
    QTimer.singleShot(tre, lambda: ha.start())


def hien_lan_luot(cac_widget: list[QWidget], ms: int = 320, cach: int = 70) -> None:
    """Các widget lần lượt hiện dần (thẻ số liệu, dòng chữ màn chào)."""
    for i, w in enumerate(cac_widget):
        hien_dan(w, ms, i * cach)


def dem_so(nhan: QLabel, den: float, dinh_dang: Callable[[float], str] = lambda v: f"{int(round(v))}",
           ms: int = 650) -> None:
    """Số trên nhãn chạy từ 0 đến ``den``."""
    ha = QVariantAnimation(nhan)
    ha.setStartValue(0.0)
    ha.setEndValue(float(den))
    ha.setDuration(ms)
    ha.setEasingCurve(QEasingCurve.Type.OutCubic)
    ha.valueChanged.connect(lambda v: nhan.setText(dinh_dang(v)))
    _giu(ha)
    ha.start()


# ---------- thông báo nổi ----------
_KIEU = {
    "thanh_cong": ("circle-check", M.XANH_NHAT, M.XANH_DAM, "thanh_cong"),
    "thong_tin": ("info", M.CAM_NHAT, M.CAM_DAM, "thong_tin"),
    "canh_bao": ("triangle-alert", M.HO_PHACH_NHAT, M.HO_PHACH, "canh_bao"),
    "loi": ("circle-x", M.DO_NHAT, M.DO, "loi"),
}


class ThongBao(QFrame):
    """Thẻ thông báo trượt vào góc trên bên phải cửa sổ, tự ẩn sau vài giây. Gọi qua ``thong_bao(...)``."""

    RONG = 380
    LE = 20

    def __init__(self, cha: QWidget, kieu: str, tieu_de: str, noi_dung: str = ""):
        super().__init__(cha)
        ten_bt, nen, mau, _ = _KIEU[kieu]
        self.setObjectName("thongBao")
        self.setStyleSheet(
            f"QFrame#thongBao {{ background: {M.THE}; border: 1px solid {M.VIEN}; border-left: 4px solid {mau};"
            f" border-radius: 10px; }}")
        self.setFixedWidth(self.RONG)
        hang = QHBoxLayout(self)
        hang.setContentsMargins(14, 12, 12, 12)
        hang.setSpacing(12)
        chip = QLabel()
        chip.setFixedSize(32, 32)
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chip.setPixmap(bieu_tuong.anh(ten_bt, mau, 18))
        chip.setStyleSheet(f"background: {nen}; border-radius: 16px; border: none;")
        hang.addWidget(chip, 0, Qt.AlignmentFlag.AlignTop)
        cot = QVBoxLayout()
        cot.setSpacing(2)
        t = QLabel(tieu_de)
        t.setWordWrap(True)
        t.setFont(phong(14, QFont.Weight.DemiBold))
        t.setStyleSheet("border: none;")
        cot.addWidget(t)
        if noi_dung:
            n = QLabel(noi_dung)
            n.setWordWrap(True)
            n.setFont(phong(12.5))
            n.setStyleSheet(f"color: {M.CHU_PHU}; border: none;")
            cot.addWidget(n)
        hang.addLayout(cot, 1)
        dong = QLabel()
        dong.setPixmap(bieu_tuong.anh("x", M.CHU_MO, 14))
        dong.setStyleSheet("border: none;")
        dong.setCursor(Qt.CursorShape.PointingHandCursor)
        dong.mousePressEvent = lambda _e: self.dong()
        hang.addWidget(dong, 0, Qt.AlignmentFlag.AlignTop)
        self.adjustSize()
        self._dang_dong = False

    def _vi_tri_dich(self, thu_tu: int) -> QPoint:
        cha = self.parentWidget()
        y = self.LE
        for tb in _cac_thong_bao(cha)[:thu_tu]:
            y += tb.height() + 10
        return QPoint(cha.width() - self.RONG - self.LE, y)

    def hien(self, giay: float = 3.4) -> None:
        cac = _cac_thong_bao(self.parentWidget())
        dich = self._vi_tri_dich(cac.index(self))
        self.move(dich + QPoint(self.RONG // 3, 0))
        self.show()
        self.raise_()
        mo = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(mo)
        nhom = QParallelAnimationGroup(self)
        truot = QPropertyAnimation(self, b"pos")
        truot.setDuration(280)
        truot.setEndValue(dich)
        truot.setEasingCurve(QEasingCurve.Type.OutCubic)
        hien = QPropertyAnimation(mo, b"opacity")
        hien.setDuration(220)
        hien.setStartValue(0.0)
        hien.setEndValue(1.0)
        nhom.addAnimation(truot)
        nhom.addAnimation(hien)
        nhom.finished.connect(lambda: self.setGraphicsEffect(None))
        _giu(nhom).start()
        QTimer.singleShot(int(giay * 1000), self.dong)

    def dong(self) -> None:
        if self._dang_dong:
            return
        self._dang_dong = True
        mo = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(mo)
        ha = QPropertyAnimation(mo, b"opacity")
        ha.setDuration(200)
        ha.setStartValue(1.0)
        ha.setEndValue(0.0)
        cha = self.parentWidget()

        def xong():
            self.hide()
            self.deleteLater()
            for i, tb in enumerate(t for t in _cac_thong_bao(cha) if t is not self):
                tb.move(tb._vi_tri_dich(i))

        ha.finished.connect(xong)
        _giu(ha).start()


def _cac_thong_bao(cha: QWidget) -> list[ThongBao]:
    return [w for w in cha.findChildren(ThongBao, options=Qt.FindChildOption.FindDirectChildrenOnly)
            if not w._dang_dong]


def thong_bao(w: QWidget, kieu: str, tieu_de: str, noi_dung: str = "", am: bool = True) -> ThongBao:
    """Hiện thông báo nổi trên cửa sổ chứa ``w``. ``kieu``: thanh_cong | thong_tin | canh_bao | loi."""
    cua_so = w.window()
    tb = ThongBao(cua_so, kieu, tieu_de, noi_dung)
    tb.hien()
    if am:
        am_thanh.phat(_KIEU[kieu][3])
    return tb
