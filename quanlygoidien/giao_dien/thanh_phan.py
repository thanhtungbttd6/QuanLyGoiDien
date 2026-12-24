"""Thành phần giao diện dùng chung. Màn hình mới ghép từ đây, không tự đặt màu / phông."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QAbstractButton, QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSizePolicy,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from quanlygoidien.giao_dien import bieu_tuong
from quanlygoidien.giao_dien.chu_de import BO_GOC_NHO, M, phong, phong_nhan, phong_tieu_de


def nut(chu: str, kieu: str = "", ten_bieu_tuong: str | None = None) -> QPushButton:
    """Nút lệnh. ``kieu``: ``chinh`` (cam, hành động chính – mỗi màn một nút), ``phu`` (xanh), ``nhe`` (không viền),
    để trống = nút trắng viền mảnh."""
    b = QPushButton(chu)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFont(phong(13.5, QFont.Weight.DemiBold))
    if kieu:
        b.setProperty("kieu", kieu)
    if ten_bieu_tuong:
        b.setText(f" {chu}")  # Qt đặt chữ quá sát biểu tượng
        mau = {"chinh": "#FFFFFF", "phu": M.XANH_DAM}.get(kieu, M.CHU_PHU)
        b.setIcon(bieu_tuong.icon(ten_bieu_tuong, mau, 16, mau_re=None if kieu else M.CAM_DAM))
        b.setIconSize(QSize(16, 16))
    return b


class NutDieuHuong(QAbstractButton):
    """Mục trên thanh điều hướng: biểu tượng + chữ. Rê chuột: nền cam rất nhạt, biểu tượng chuyển cam.
    Đang chọn: nền cam nhạt, chữ cam đậm, vạch cam bên trái."""

    CAO = 42

    def __init__(self, chu: str, ten_bieu_tuong: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setText(chu)
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(self.CAO)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._anh = {
            "thuong": bieu_tuong.anh(ten_bieu_tuong, M.XANH_DAM, 20),
            "nhan": bieu_tuong.anh(ten_bieu_tuong, M.CAM, 20),
        }
        self._re = False

    def enterEvent(self, e):  # noqa: N802
        self._re = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        self._re = False
        self.update()
        super().leaveEvent(e)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(200, self.CAO)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        khung = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        chon = self.isChecked()
        if chon or self._re:
            duong = QPainterPath()
            duong.addRoundedRect(khung, BO_GOC_NHO, BO_GOC_NHO)
            p.fillPath(duong, M.q(M.CAM_NHAT if chon else M.CAM_NHAT_2))
        if chon:
            p.fillRect(QRectF(0, 11, 3, self.height() - 22), M.q(M.CAM))
        p.drawPixmap(14, (self.height() - 20) // 2, self._anh["nhan" if (chon or self._re) else "thuong"])
        p.setFont(phong(14, QFont.Weight.DemiBold if chon else QFont.Weight.Medium))
        p.setPen(M.q(M.CAM_DAM if chon else (M.CHU if self._re else "#33423A")))
        p.drawText(QRectF(46, 0, self.width() - 52, self.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        p.end()


class The(QFrame):
    """Thẻ nền trắng, viền mảnh, bo góc. ``noi_dung`` là layout dọc bên trong."""

    def __init__(self, tieu_de: str | None = None, parent: QWidget | None = None, le: int = 20):
        super().__init__(parent)
        self.setObjectName("the")
        self.noi_dung = QVBoxLayout(self)
        self.noi_dung.setContentsMargins(le, le - 2, le, le)
        self.noi_dung.setSpacing(12)
        if tieu_de:
            nhan = QLabel(tieu_de)
            nhan.setFont(phong(15, QFont.Weight.DemiBold))
            self.noi_dung.addWidget(nhan)


class TheChiSo(The):
    """Thẻ chỉ số: chip biểu tượng màu + nhãn + số lớn + dòng phụ. ``tong`` màu: ``cam`` | ``xanh`` | ``ho_phach`` | ``do``."""

    _TONG = {
        "cam": (M.CAM_NHAT, M.CAM_DAM),
        "xanh": (M.XANH_NHAT, M.XANH_DAM),
        "ho_phach": (M.HO_PHACH_NHAT, M.HO_PHACH),
        "do": (M.DO_NHAT, M.DO),
    }

    def __init__(self, nhan: str, ten_bieu_tuong: str, tong: str = "xanh", parent: QWidget | None = None):
        super().__init__(parent=parent, le=18)
        nen, mau = self._TONG[tong]
        hang = QHBoxLayout()
        hang.setSpacing(10)
        chip = QLabel()
        chip.setFixedSize(34, 34)
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chip.setPixmap(bieu_tuong.anh(ten_bieu_tuong, mau, 18))
        chip.setStyleSheet(f"background: {nen}; border-radius: 9px;")
        hang.addWidget(chip)
        ten = QLabel(nhan)
        ten.setFont(phong_nhan(13))
        ten.setStyleSheet(f"color: {M.CHU_PHU};")
        hang.addWidget(ten, 1)
        self.noi_dung.addLayout(hang)
        self.so = QLabel("0")
        self.so.setFont(phong_tieu_de(34))
        self.noi_dung.addWidget(self.so)
        self.phu = QLabel("")
        self.phu.setFont(phong(12.5))
        self.phu.setStyleSheet(f"color: {M.CHU_PHU};")
        self.noi_dung.addWidget(self.phu)

    def dat(self, so: str | int, phu: str = "") -> None:
        self.so.setText(str(so))
        self.phu.setText(phu)


class TieuDeTrang(QWidget):
    """Tiêu đề trang (phông Lora) + dòng mô tả + vùng nút bên phải (``them_nut``)."""

    def __init__(self, tieu_de: str, mo_ta: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        hang = QHBoxLayout(self)
        hang.setContentsMargins(0, 0, 0, 0)
        cot = QVBoxLayout()
        cot.setSpacing(4)
        self.tieu_de = QLabel(tieu_de)
        self.tieu_de.setFont(phong_tieu_de(30))
        cot.addWidget(self.tieu_de)
        self.mo_ta = QLabel(mo_ta)
        self.mo_ta.setFont(phong(14))
        self.mo_ta.setStyleSheet(f"color: {M.CHU_PHU};")
        self.mo_ta.setVisible(bool(mo_ta))
        cot.addWidget(self.mo_ta)
        hang.addLayout(cot, 1)
        self._nut = QHBoxLayout()
        self._nut.setSpacing(8)
        hang.addLayout(self._nut)

    def them_nut(self, b: QPushButton) -> QPushButton:
        self._nut.addWidget(b, 0, Qt.AlignmentFlag.AlignBottom)
        return b


class Chip(QLabel):
    """Nhãn trạng thái bo tròn. ``tong``: ``cam`` | ``xanh`` | ``ho_phach`` | ``do`` | ``xam``."""

    _TONG = {
        "cam": (M.CAM_NHAT, M.CAM_DAM),
        "xanh": (M.XANH_NHAT, M.XANH_DAM),
        "ho_phach": (M.HO_PHACH_NHAT, M.HO_PHACH),
        "do": (M.DO_NHAT, M.DO),
        "xam": (M.NEN_PHU, M.CHU_PHU),
    }

    def __init__(self, chu: str, tong: str = "xanh", parent: QWidget | None = None):
        super().__init__(chu, parent)
        nen, mau = self._TONG[tong]
        self.setFont(phong(12, QFont.Weight.DemiBold))
        self.setStyleSheet(f"background: {nen}; color: {mau}; border-radius: 10px; padding: 3px 10px;")
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)


class TrangThaiTrong(QWidget):
    """Khối "chưa có dữ liệu": biểu tượng trong vòng tròn + tiêu đề + mô tả + nút (tuỳ chọn)."""

    bam = Signal()

    def __init__(self, ten_bieu_tuong: str, tieu_de: str, mo_ta: str = "", chu_nut: str | None = None,
                 parent: QWidget | None = None):
        super().__init__(parent)
        cot = QVBoxLayout(self)
        cot.setContentsMargins(16, 24, 16, 24)
        cot.setSpacing(8)
        cot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vong = QLabel()
        vong.setFixedSize(56, 56)
        vong.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vong.setPixmap(bieu_tuong.anh(ten_bieu_tuong, M.XANH, 26))
        vong.setStyleSheet(f"background: {M.XANH_NHAT}; border-radius: 28px;")
        cot.addWidget(vong, 0, Qt.AlignmentFlag.AlignHCenter)
        cot.addSpacing(4)
        t = QLabel(tieu_de)
        t.setFont(phong(15, QFont.Weight.DemiBold))
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cot.addWidget(t)
        if mo_ta:
            m = QLabel(mo_ta)
            m.setWordWrap(True)
            m.setFont(phong(13))
            m.setAlignment(Qt.AlignmentFlag.AlignCenter)
            m.setStyleSheet(f"color: {M.CHU_PHU};")
            m.setMaximumWidth(460)
            # bọc trong hàng có lề co giãn: nhãn xuống dòng mới tính đúng chiều cao
            hang = QHBoxLayout()
            hang.addStretch(1)
            hang.addWidget(m, 4)
            hang.addStretch(1)
            cot.addLayout(hang)
        if chu_nut:
            cot.addSpacing(6)
            b = nut(chu_nut, "phu")
            b.clicked.connect(self.bam)
            cot.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)


def o_bang(chu: object, dam: bool = False, phai: bool = False, mau: str | None = None) -> QTableWidgetItem:
    """Ô chữ của bảng. ``dam``: cột chính (tên, tên buổi); ``phai``: cột số căn phải."""
    o = QTableWidgetItem(str(chu))
    if dam:
        o.setFont(phong(15, QFont.Weight.Bold))
    if phai:
        o.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    if mau:
        o.setForeground(M.q(mau))
    return o


def tao_bang(tieu_de_cot: list[str], cot_gian: int | None = None) -> QTableWidget:
    """Bảng chuẩn: không kẻ ô, chọn cả dòng, tiêu đề cột căn trái nền xanh nhạt, dòng cao 40 px."""
    bang = QTableWidget(0, len(tieu_de_cot))
    bang.setHorizontalHeaderLabels(tieu_de_cot)
    bang.setFont(phong(14))
    bang.horizontalHeader().setFont(phong(14, QFont.Weight.Bold))
    bang.setShowGrid(False)
    bang.verticalHeader().hide()
    bang.verticalHeader().setDefaultSectionSize(40)
    bang.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    bang.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    bang.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    tieu_de = bang.horizontalHeader()
    tieu_de.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    tieu_de.setHighlightSections(False)
    if cot_gian is None:
        tieu_de.setStretchLastSection(True)
    else:
        tieu_de.setSectionResizeMode(cot_gian, QHeaderView.ResizeMode.Stretch)
    return bang


class NutBieuTuong(QPushButton):
    """Nút chỉ có biểu tượng (sửa, xoá…): xám khi thường, rê chuột đổi màu biểu tượng và nền nhạt.
    ``xoa=True``: rê chuột chuyển đỏ."""

    def __init__(self, ten_bieu_tuong: str, goi_y: str, xoa: bool = False, co: int = 32,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setProperty("kieu", "bieu_tuong_xoa" if xoa else "bieu_tuong")
        self.setToolTip(goi_y)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(co, co)
        self._thuong = bieu_tuong.icon(ten_bieu_tuong, M.CHU_MO, 17)
        self._re = bieu_tuong.icon(ten_bieu_tuong, M.DO if xoa else M.CAM_DAM, 17)
        self.setIcon(self._thuong)
        self.setIconSize(QSize(17, 17))

    def enterEvent(self, e):  # noqa: N802
        self.setIcon(self._re)
        super().enterEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        self.setIcon(self._thuong)
        super().leaveEvent(e)
