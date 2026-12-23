"""Danh sách quân nhân vẽ bằng delegate: hai dòng chữ bên trái, các cột ngắn và biểu tượng bên phải.
Dùng cho bảng theo dõi buổi gọi và ô chọn chiến sĩ (hơn 100 dòng vẫn mượt vì không tạo widget cho từng dòng)."""

from __future__ import annotations

from dataclasses import dataclass, field

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QAbstractItemView, QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate

from quanlygoidien.giao_dien import bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong

TONG = {"xanh": M.XANH_DAM, "ho_phach": M.HO_PHACH, "do": M.DO, "cam": M.CAM_DAM, "xam": M.CHU_PHU, "mo": M.CHU_MO}
_VAI = Qt.ItemDataRole.UserRole


@dataclass
class Dong:
    ma: int
    chinh: str
    phu: str
    tong_phu: str = "xam"
    cot: list[tuple[str, str, str]] = field(default_factory=list)   # (dòng trên, dòng dưới, tông màu)
    goi_y: str = ""
    mo: bool = False      # không chọn được, chữ mờ


class _Ve(QStyledItemDelegate):
    CAO = 54

    def __init__(self, cha, rong_cot: list[int], bieu_tuong_cuoi: str | None):
        super().__init__(cha)
        self.rong_cot = rong_cot
        self._bt = (bieu_tuong.anh(bieu_tuong_cuoi, M.CHU_MO, 17), bieu_tuong.anh(bieu_tuong_cuoi, M.CAM_DAM, 17)
                    ) if bieu_tuong_cuoi else None

    def sizeHint(self, *_):  # noqa: N802
        return QSize(100, self.CAO)

    def paint(self, p: QPainter, o, chi_so):
        d: Dong = chi_so.data(_VAI)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        khung = QRectF(o.rect)
        re = bool(o.state & QStyle.StateFlag.State_MouseOver) and not d.mo
        if o.state & QStyle.StateFlag.State_Selected or re:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(M.q(M.CAM_NHAT if o.state & QStyle.StateFlag.State_Selected else M.CAM_NHAT_2))
            p.drawRoundedRect(khung.adjusted(3, 2, -3, -2), 8, 8)
        phai = khung.right() - 12
        if self._bt:
            phai -= 20
            if not d.mo:
                p.drawPixmap(int(phai), int(khung.center().y() - 8), self._bt[1 if re else 0])
            phai -= 8
        tren, duoi = QRectF(0, khung.top() + 8, 0, 20), QRectF(0, khung.top() + 28, 0, 18)
        can = Qt.AlignmentFlag.AlignVCenter
        for rong, (a, b, tong) in reversed(list(zip(self.rong_cot, d.cot))):
            phai -= rong
            mau = M.q(TONG["mo" if d.mo else tong])
            p.setPen(mau)
            p.setFont(phong(13, QFont.Weight.DemiBold))
            o_tren = QRectF(phai, tren.y(), rong - 6, 20) if b else QRectF(phai, khung.top(), rong - 6, khung.height())
            p.drawText(o_tren, can | Qt.AlignmentFlag.AlignLeft, a)
            if b:
                p.setPen(M.q(M.CHU_PHU))
                p.setFont(phong(11.5))
                p.drawText(QRectF(phai, duoi.y(), rong - 6, 18), can | Qt.AlignmentFlag.AlignLeft, b)
        trai = khung.left() + 14
        rong = phai - trai - 8
        for chu, y, cao, f, mau in ((d.chinh, tren.y(), 20, phong(14, QFont.Weight.DemiBold), M.CHU_MO if d.mo else M.CHU),
                                    (d.phu, duoi.y(), 18, phong(12), TONG["mo" if d.mo else d.tong_phu])):
            p.setFont(f)
            p.setPen(M.q(mau))
            p.drawText(QRectF(trai, y, rong, cao), can | Qt.AlignmentFlag.AlignLeft,
                       QFontMetrics(f).elidedText(chu, Qt.TextElideMode.ElideRight, int(rong)))
        p.restore()


class DanhSachNguoi(QListWidget):
    def __init__(self, rong_cot: list[int], bieu_tuong_cuoi: str | None = None):
        super().__init__()
        self.setItemDelegate(_Ve(self, rong_cot, bieu_tuong_cuoi))
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.verticalScrollBar().setSingleStep(18)

    def dat(self, cac_dong: list[Dong]) -> None:
        """Thay toàn bộ, giữ dòng đang chọn và vị trí cuộn."""
        dang, cuon = self.ma_dang_chon(), self.verticalScrollBar().value()
        self.blockSignals(True)
        self.clear()
        for d in cac_dong:
            o = QListWidgetItem()
            o.setData(_VAI, d)
            o.setToolTip(d.goi_y)
            if d.mo:
                o.setFlags(Qt.ItemFlag.NoItemFlags)
            self.addItem(o)
            if d.ma == dang and not d.mo:
                self.setCurrentItem(o)
        self.blockSignals(False)
        self.verticalScrollBar().setValue(cuon)

    def ma_dang_chon(self) -> int | None:
        o = self.currentItem()
        return o.data(_VAI).ma if o else None

    def chon(self, ma: int) -> None:
        for i in range(self.count()):
            if self.item(i).data(_VAI).ma == ma:
                self.setCurrentRow(i)
                self.scrollToItem(self.item(i))
                return
