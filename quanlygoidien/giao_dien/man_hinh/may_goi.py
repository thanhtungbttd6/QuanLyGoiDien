"""Thẻ máy điện thoại trong buổi gọi và mặt đồng hồ lớn."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from quanlygoidien.giao_dien import bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.thanh_phan import NutBieuTuong
from quanlygoidien.nghiep_vu.buoi_goi import DongHo, dong_ho
from quanlygoidien.nghiep_vu.danh_muc import QUAN_HE

# mức đồng hồ → (nền thẻ, viền thẻ, màu nhấn, nhãn)
MUC = {
    "ranh": (M.THE, M.VIEN, M.XANH_DAM, "Sẵn sàng"),
    "chay": (M.CAM_NHAT_2, M.CAM_VIEN, M.CAM_DAM, "Đang gọi"),
    "sap_het": (M.HO_PHACH_NHAT, M.HO_PHACH, M.HO_PHACH, "Sắp hết giờ"),
    "het_gio": (M.DO_NHAT, M.DO, M.DO, "Hết giờ"),
}


def ten_nguoi_nghe(cuoc: dict) -> str:
    quan_he = QUAN_HE.get(cuoc["quan_he"], "")
    return f"{quan_he} · {cuoc['ten_nguoi_nghe']}" if cuoc["ten_nguoi_nghe"] else quan_he


class TheMay(QFrame):
    """Một máy. Bấm vào thẻ: chọn người gọi (rảnh) hoặc mở cuộc đang gọi (bận)."""

    CAO = 138
    bam = Signal(int)
    ket_thuc = Signal(int)
    bo = Signal(int)

    def __init__(self, so: int):
        super().__init__()
        self.so = so
        self.cuoc: dict | None = None
        self._muc = ""
        self._ti_le: float | None = None
        self.goi_y: dict | None = None      # người nên gọi tiếp ở máy này
        self.setObjectName("theMay")
        self.setFixedHeight(self.CAO)
        self.setMinimumWidth(210)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        cot = QVBoxLayout(self)
        cot.setContentsMargins(16, 12, 12, 16)
        cot.setSpacing(2)
        dau = QHBoxLayout()
        dau.setSpacing(8)
        self.bt = QLabel()
        self.bt.setFixedHeight(28)   # đầu thẻ cao đều dù có nút hay không
        dau.addWidget(self.bt)
        ten = QLabel(f"Máy {so}")
        ten.setFont(phong(14.5, QFont.Weight.Bold))
        dau.addWidget(ten)
        self.nhan = QLabel()
        self.nhan.setFont(phong(12, QFont.Weight.DemiBold))
        dau.addWidget(self.nhan, 1)
        self.nut_bo = NutBieuTuong("x", "Bỏ máy này khỏi buổi gọi", xoa=True, co=28)
        self.nut_bo.clicked.connect(lambda: self.bo.emit(self.so))
        dau.addWidget(self.nut_bo)
        self.nut_dung = NutBieuTuong("phone-off", "Kết thúc cuộc gọi, ghi vào sổ", xoa=True, co=28)
        self.nut_dung.clicked.connect(lambda: self.ket_thuc.emit(self.so))
        dau.addWidget(self.nut_dung)
        cot.addLayout(dau)
        cot.addStretch(1)
        self.gio = QLabel()
        self.gio.setFont(phong_tieu_de(32))
        cot.addWidget(self.gio)
        self.dong1 = QLabel()
        self.dong1.setFont(phong(14, QFont.Weight.DemiBold))
        cot.addWidget(self.dong1)
        self.dong2 = QLabel()
        self.dong2.setFont(phong(12))
        self.dong2.setStyleSheet(f"color: {M.CHU_PHU};")
        cot.addWidget(self.dong2)
        for n in (self.dong1, self.dong2):
            n.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.dat(None, False)

    def dat(self, cuoc: dict | None, bo_duoc: bool, goi_y: dict | None = None) -> None:
        self.cuoc, self.goi_y = cuoc, goi_y
        self.nut_bo.setVisible(cuoc is None and bo_duoc)
        self.nut_dung.setVisible(cuoc is not None)
        self.gio.setVisible(cuoc is not None)
        if cuoc:
            self.dong1.setText(cuoc["ho_ten"])
            self.dong2.setText(ten_nguoi_nghe(cuoc))
            self.setToolTip("Bấm để xem đồng hồ lớn, thêm giờ, ghi chú")
            self.chay(datetime.now())
        else:
            self.dong1.setText(goi_y["ho_ten"] if goi_y else "Bấm để chọn chiến sĩ")
            self.dong2.setText(f"Gọi tiếp theo · {goi_y['ky_hieu_don_vi']}" if goi_y else "Máy đang rảnh")
            self.setToolTip("")
            self._ti_le = None
            self._to("ranh")

    def chay(self, luc: datetime) -> DongHo | None:
        """Cập nhật mặt đồng hồ; trả trạng thái để màn điều hành báo hết giờ."""
        if not self.cuoc:
            return None
        d = dong_ho(self.cuoc, luc)
        if self.gio.text() != d.chu:
            self.gio.setText(d.chu)
        self._ti_le = d.ti_le
        self._to(d.muc)
        self.update()
        return d

    def _to(self, muc: str) -> None:
        if muc == self._muc:
            return
        self._muc = muc
        nen, vien, mau, nhan = MUC[muc]
        self.setStyleSheet(f"QFrame#theMay {{ background: {nen}; border: 1px solid {vien}; border-radius: 12px; }}"
                           f"QFrame#theMay:hover {{ border: 1px solid {M.CAM}; }}")
        self.nhan.setText(nhan)
        self.nhan.setStyleSheet(f"color: {mau};")
        self.gio.setStyleSheet(f"color: {mau};")
        self.bt.setPixmap(bieu_tuong.anh("smartphone" if muc == "ranh" else "phone-call", mau, 18))

    def paintEvent(self, e):  # noqa: N802
        super().paintEvent(e)
        if self._ti_le is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        nen = QRectF(16, self.height() - 10, self.width() - 32, 4)
        p.setBrush(M.q(M.VIEN))
        p.drawRoundedRect(nen, 2, 2)
        nen.setWidth(max(4.0, nen.width() * min(1.0, self._ti_le)))
        p.setBrush(M.q(MUC[self._muc][2]))
        p.drawRoundedRect(nen, 2, 2)
        p.end()

    def mouseReleaseEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.bam.emit(self.so)
        super().mouseReleaseEvent(e)


class TheThemMay(QFrame):
    """Ô nét đứt "Thêm máy"."""

    bam = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("themMay")
        self.setFixedHeight(TheMay.CAO)
        self.setMinimumWidth(210)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            f"QFrame#themMay {{ background: transparent; border: 1.5px dashed {M.VIEN_DAM}; border-radius: 12px; }}"
            f"QFrame#themMay:hover {{ background: {M.CAM_NHAT_2}; border-color: {M.CAM}; }}")
        cot = QVBoxLayout(self)
        cot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cot.setSpacing(6)
        bt = QLabel()
        bt.setPixmap(bieu_tuong.anh("plus", M.CAM_DAM, 24))
        cot.addWidget(bt, 0, Qt.AlignmentFlag.AlignHCenter)
        self.chu = QLabel()
        self.chu.setFont(phong(14, QFont.Weight.DemiBold))
        self.chu.setStyleSheet(f"color: {M.CAM_DAM};")
        cot.addWidget(self.chu, 0, Qt.AlignmentFlag.AlignHCenter)

    def mouseReleaseEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.bam.emit()
        super().mouseReleaseEvent(e)


class MatDongHo(QWidget):
    """Đồng hồ lớn trong hộp thoại: vòng tiến độ + số ở giữa."""

    def __init__(self, cuoc: dict):
        super().__init__()
        self.cuoc = cuoc
        self.setFixedSize(260, 260)
        self.chay(datetime.now())

    def chay(self, luc: datetime) -> None:
        self._d = dong_ho(self.cuoc, luc)
        self.update()

    def paintEvent(self, _e):  # noqa: N802
        d = self._d
        mau = M.q(MUC[d.muc][2])
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        vong = QRectF(self.rect()).adjusted(12, 12, -12, -12)
        p.setPen(QPen(M.q(M.NEN_PHU), 12))
        p.drawEllipse(vong)
        con = 1.0 if d.ti_le is None else (1.0 if d.muc == "het_gio" else 1.0 - d.ti_le)
        p.setPen(QPen(mau, 12, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(vong, 90 * 16, int(con * 360 * 16))
        p.setPen(mau)
        p.setFont(phong_tieu_de(56 if len(d.chu) < 6 else 44))
        p.drawText(QRectF(self.rect()).adjusted(0, -10, 0, -10), Qt.AlignmentFlag.AlignCenter, d.chu)
        p.setPen(M.q(M.CHU_PHU))
        p.setFont(phong(13, QFont.Weight.Medium))
        chu = {"het_gio": "quá giờ"}.get(d.muc, "đã gọi" if d.ti_le is None else "còn lại")
        p.drawText(QRectF(0, 160, self.width(), 24), Qt.AlignmentFlag.AlignCenter, chu)
        p.end()
