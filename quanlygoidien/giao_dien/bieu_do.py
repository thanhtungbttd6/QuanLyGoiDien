"""Biểu đồ tự vẽ (không cần thư viện ngoài): cột, thanh ngang, lưới đậm nhạt.

Mỗi biểu đồ một màu xanh; phần đang xem tô cam. Trị số in cạnh cột / thanh nên không cần trục số. Rê chuột: chú giải
đầy đủ. Bấm cột / thanh có ``ma``: phát ``bam(ma)``.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QToolTip, QWidget

from quanlygoidien.giao_dien.chu_de import M, phong

_GIUA = Qt.AlignmentFlag.AlignCenter
_TRAI = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
_PHAI = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight


@dataclass
class Muc:
    nhan: str
    gia_tri: float
    hien: str                 # trị số in trên biểu đồ
    goi_y: str = ""
    ma: int | None = None     # có mã thì bấm được
    noi: bool = False         # thuộc phần đang xem → màu cam
    toi_da: float | None = None   # thanh ngang: chiều dài nền (ví dụ quân số)
    phu: str = ""             # thanh ngang: chữ nhỏ dưới nhãn
    phai: str = ""            # thanh ngang: cột chữ cuối hàng


class _BieuDo(QWidget):
    bam = Signal(int)

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.muc: list[Muc] = []
        self._vung: list[QRectF] = []     # vùng rê / bấm, rộng hơn hình vẽ
        self._re = -1
        self._mo = 1.0
        self._ha = QVariantAnimation(self, duration=420, startValue=0.0, endValue=1.0)
        self._ha.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._ha.valueChanged.connect(self._mo_dan)

    def _mo_dan(self, v: float) -> None:
        self._mo = v
        self.update()

    def _nap(self, muc: list[Muc]) -> None:
        self.muc, self._re = muc, -1
        self.setAccessibleDescription("; ".join(f"{m.nhan}: {m.hien}" for m in muc))
        self._ha.stop()
        self._ha.start()

    def mouseMoveEvent(self, e):  # noqa: N802
        i = next((i for i, v in enumerate(self._vung) if v.contains(e.position())), -1)
        if i != self._re:
            self._re = i
            co = 0 <= i < len(self.muc)
            self.setCursor(Qt.CursorShape.PointingHandCursor if co and self.muc[i].ma is not None
                           else Qt.CursorShape.ArrowCursor)
            if co and self.muc[i].goi_y:
                QToolTip.showText(e.globalPosition().toPoint(), self.muc[i].goi_y, self)
            else:
                QToolTip.hideText()
            self.update()

    def leaveEvent(self, _e):  # noqa: N802
        self._re = -1
        self.update()

    def mouseReleaseEvent(self, e):  # noqa: N802
        i = next((i for i, v in enumerate(self._vung) if v.contains(e.position())), -1)
        if e.button() == Qt.MouseButton.LeftButton and 0 <= i < len(self.muc) and self.muc[i].ma is not None:
            self.bam.emit(self.muc[i].ma)

    def _trong(self, p: QPainter) -> None:
        p.setPen(M.q(M.CHU_MO))
        p.setFont(phong(13))
        p.drawText(self.rect(), _GIUA, "Chưa có số liệu")


def _thanh_dung(r: QRectF, bo: float = 4) -> QPainterPath:
    """Cột bo hai góc trên, vuông ở chân."""
    bo = min(bo, r.height(), r.width() / 2)
    d = QPainterPath()
    d.moveTo(r.bottomLeft())
    d.lineTo(r.left(), r.top() + bo)
    d.quadTo(r.topLeft(), r.topLeft() + QPointF(bo, 0))
    d.lineTo(r.right() - bo, r.top())
    d.quadTo(r.topRight(), r.topRight() + QPointF(0, bo))
    d.lineTo(r.bottomRight())
    d.closeSubpath()
    return d


def _thanh_nam(r: QRectF, bo: float = 4) -> QPainterPath:
    """Thanh ngang vuông ở gốc, bo hai góc cuối."""
    bo = min(bo, r.width(), r.height() / 2)
    d = QPainterPath()
    d.moveTo(r.topLeft())
    d.lineTo(r.right() - bo, r.top())
    d.quadTo(r.topRight(), r.topRight() + QPointF(0, bo))
    d.lineTo(r.right(), r.bottom() - bo)
    d.quadTo(r.bottomRight(), r.bottomRight() - QPointF(bo, 0))
    d.lineTo(r.bottomLeft())
    d.closeSubpath()
    return d


class BieuDoCot(_BieuDo):
    """Cột đứng, trị số trên đầu cột, đường bình quân nét đứt (tuỳ chọn)."""

    def __init__(self, cao: int = 210, mau: str = M.XANH_BIEU_DO):
        super().__init__()
        self.setFixedHeight(cao)
        self.setMinimumWidth(220)
        self.mau = mau
        self.moc: tuple[float, str] | None = None

    def dat(self, muc: list[Muc], moc: tuple[float, str] | None = None) -> None:
        self.moc = moc if moc and moc[0] > 0 else None
        self._nap(muc)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._vung = []
        if not self.muc:
            self._trong(p)
            return
        tren, chan = 24.0 + (18 if self.moc else 0), self.height() - 26.0
        cao = chan - tren
        dinh = max([m.gia_tri for m in self.muc] + [self.moc[0] if self.moc else 0]) or 1
        buoc = self.width() / len(self.muc)
        rong = min(24.0 if len(self.muc) > 7 else 34.0, buoc * 0.6)
        p.setPen(QPen(M.q(M.VIEN_DAM), 1))
        p.drawLine(0, int(chan) + 1, self.width(), int(chan) + 1)
        for i, m in enumerate(self.muc):
            giua = buoc * (i + 0.5)
            h = cao * m.gia_tri / dinh * self._mo
            cot = QRectF(giua - rong / 2, chan - h, rong, h)
            self._vung.append(QRectF(buoc * i, 0, buoc, self.height()))
            if i == self._re:
                p.fillRect(self._vung[-1].adjusted(1, 0, -1, -24), M.q(M.CAM_NHAT_2))
            if h > 0:
                p.fillPath(_thanh_dung(cot), M.q(M.CAM if m.noi else self.mau))
        if self.moc:
            y = chan - cao * self.moc[0] / dinh
            p.setPen(QPen(M.q(M.CHU_PHU), 1.5, Qt.PenStyle.CustomDashLine))
            but = p.pen()
            but.setDashPattern([4, 3])
            p.setPen(but)
            p.drawLine(0, int(y), self.width(), int(y))
            p.setFont(phong(11.5, QFont.Weight.Medium))
            p.drawText(QRectF(0, 0, self.width(), 18), _PHAI, f"┄ {self.moc[1]}")
        for i, m in enumerate(self.muc):
            y = chan - cao * m.gia_tri / dinh * self._mo
            f = phong(12, QFont.Weight.Bold if m.noi else QFont.Weight.DemiBold)
            p.setFont(f)
            if QFontMetrics(f).horizontalAdvance(m.hien) <= buoc + 2:
                o = QRectF(buoc * i, y - 19, buoc, 17)
                if self.moc:      # nền nhỏ để đường bình quân không cắt qua chữ số
                    w = QFontMetrics(f).horizontalAdvance(m.hien) + 4
                    p.fillRect(QRectF(o.center().x() - w / 2, o.y() + 1, w, 15),
                               M.q(M.CAM_NHAT_2 if i == self._re else M.THE))
                p.setPen(M.q(M.CHU))
                p.drawText(o, _GIUA, m.hien)
            p.setPen(M.q(M.CHU if m.noi else M.CHU_PHU))
            p.setFont(phong(11.5, QFont.Weight.Bold if m.noi else QFont.Weight.Normal))
            p.drawText(QRectF(buoc * i, chan + 6, buoc, 18), _GIUA, m.nhan)
        p.end()


class BieuDoNgang(_BieuDo):
    """Thanh ngang: nhãn bên trái, thanh ở giữa (có nền nếu ``toi_da``), trị số và cột chữ bên phải."""

    def __init__(self, rong_nhan: int = 130, rong_so: int = 60, rong_phai: int = 0, cao_dong: int = 34):
        super().__init__()
        self.rong_nhan, self.rong_so, self.rong_phai, self.cao_dong = rong_nhan, rong_so, rong_phai, cao_dong
        self.setMinimumHeight(90)

    def dat(self, muc: list[Muc]) -> None:
        self.setFixedHeight(max(90, len(muc) * self.cao_dong))
        self._nap(muc)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._vung = []
        if not self.muc:
            self._trong(p)
            return
        dinh = max(m.toi_da if m.toi_da is not None else m.gia_tri for m in self.muc) or 1
        trai = self.rong_nhan + 8
        dai = max(30, self.width() - trai - self.rong_so - self.rong_phai - 12)
        for i, m in enumerate(self.muc):
            hang = QRectF(0, i * self.cao_dong, self.width(), self.cao_dong)
            self._vung.append(hang)
            if m.noi or i == self._re:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(M.q(M.CAM_NHAT if m.noi else M.CAM_NHAT_2))
                p.drawRoundedRect(hang.adjusted(0, 1, 0, -1), 6, 6)
            f = phong(13, QFont.Weight.DemiBold)
            p.setFont(f)
            p.setPen(M.q(M.CHU))
            chu = QFontMetrics(f).elidedText(m.nhan, Qt.TextElideMode.ElideRight, self.rong_nhan - 8)
            if m.phu:
                p.drawText(QRectF(8, hang.y() + hang.height() / 2 - 17, self.rong_nhan, 18), _TRAI, chu)
                p.setFont(phong(11.5))
                p.setPen(M.q(M.CHU_PHU))
                p.drawText(QRectF(8, hang.y() + hang.height() / 2, self.rong_nhan, 16), _TRAI, m.phu)
            else:
                p.drawText(QRectF(8, hang.y(), self.rong_nhan, hang.height()), _TRAI, chu)
            y = hang.center().y() - 6
            if m.toi_da is not None:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(M.q(M.XANH_VUA))
                p.drawRoundedRect(QRectF(trai, y, dai * m.toi_da / dinh, 12), 4, 4)
            w = dai * m.gia_tri / dinh * self._mo
            if w > 0:
                p.fillPath(_thanh_nam(QRectF(trai, y, w, 12)), M.q(M.XANH))
            cuoi = trai + dai + 6
            p.setFont(phong(13, QFont.Weight.DemiBold))
            p.setPen(M.q(M.CHU))
            p.drawText(QRectF(cuoi, hang.y(), self.rong_so, hang.height()), _TRAI, m.hien)
            if m.phai:
                p.setFont(phong(12))
                p.setPen(M.q(M.CHU_PHU))
                p.drawText(QRectF(self.width() - self.rong_phai - 6, hang.y(), self.rong_phai, hang.height()),
                           _PHAI, m.phai)
        p.end()


class LuoiDamNhat(_BieuDo):
    """Bảng ô màu: hàng × cột, ô đậm hơn = tỷ lệ cao hơn, trị số phần trăm in trong ô."""

    CAO_O, DAU = 34, 24

    def __init__(self, rong_nhan: int = 130):
        super().__init__()
        self.rong_nhan = rong_nhan
        self.hang: list[str] = []
        self.cot: list[str] = []
        self.noi: set[int] = set()

    def dat(self, hang: list[str], cot: list[str], o: list[list[tuple[float, str]]], noi: set[int]) -> None:
        """``o[hàng][cột]`` = (tỷ lệ 0..1, chú giải); ``noi``: cột thuộc kỳ đang xem."""
        self.hang, self.cot, self.noi = hang, cot, noi
        self.setFixedHeight(max(90, self.DAU + len(hang) * self.CAO_O))
        self._nap([Muc(f"{h} {c}", o[i][j][0], f"{o[i][j][0]:.0%}", o[i][j][1])
                   for i, h in enumerate(hang) for j, c in enumerate(cot)])

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._vung = []
        if not self.muc:
            self._trong(p)
            return
        rong = (self.width() - self.rong_nhan) / len(self.cot)
        for j, c in enumerate(self.cot):
            p.setFont(phong(11.5, QFont.Weight.Bold if j in self.noi else QFont.Weight.Normal))
            p.setPen(M.q(M.CAM_DAM if j in self.noi else M.CHU_PHU))
            p.drawText(QRectF(self.rong_nhan + j * rong, 0, rong, self.DAU - 4), _GIUA, c)
        f = phong(13, QFont.Weight.DemiBold)
        for i, h in enumerate(self.hang):
            y = self.DAU + i * self.CAO_O
            p.setFont(f)
            p.setPen(M.q(M.CHU))
            p.drawText(QRectF(0, y, self.rong_nhan, self.CAO_O), _TRAI,
                       QFontMetrics(f).elidedText(h, Qt.TextElideMode.ElideRight, self.rong_nhan - 8))
            for j in range(len(self.cot)):
                m = self.muc[i * len(self.cot) + j]
                o = QRectF(self.rong_nhan + j * rong, y, rong, self.CAO_O)
                self._vung.append(o)
                nen = _pha(M.XANH_NHAT, M.XANH_DAM, m.gia_tri) if m.gia_tri else M.q(M.NEN_PHU)
                p.setPen(QPen(M.q(M.CAM), 2) if len(self._vung) - 1 == self._re else Qt.PenStyle.NoPen)
                p.setBrush(nen)
                p.drawRoundedRect(o.adjusted(1, 1, -1, -1), 4, 4)
                p.setFont(phong(12, QFont.Weight.DemiBold))
                p.setPen(M.q(M.THE if m.gia_tri > 0.8 else M.CHU))
                p.drawText(o, _GIUA, m.hien)
        p.end()


def _pha(a: str, b: str, t: float) -> QColor:
    x, y = QColor(a), QColor(b)
    t = max(0.0, min(1.0, t))
    return QColor(*(round(u + (v - u) * t) for u, v in zip(x.getRgb()[:3], y.getRgb()[:3])))
