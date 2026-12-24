"""Lớp nền cho màn hình và ô chọn đơn vị dùng chung."""

from __future__ import annotations

from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien.thanh_phan import TieuDeTrang


class ManHinh(QWidget):
    """Một phân hệ: tiêu đề trang + vùng nội dung cuộn được (``self.than``)."""

    TIEU_DE = ""
    MO_TA = ""

    def __init__(self, kho: Kho, parent: QWidget | None = None):
        super().__init__(parent)
        self.kho = kho
        ngoai = QVBoxLayout(self)
        ngoai.setContentsMargins(0, 0, 0, 0)
        cuon = QScrollArea()
        cuon.setWidgetResizable(True)
        cuon.setFrameShape(QScrollArea.Shape.NoFrame)
        ngoai.addWidget(cuon)
        trong = QWidget()
        cuon.setWidget(trong)
        self.than = QVBoxLayout(trong)
        self.than.setContentsMargins(40, 32, 40, 32)
        self.than.setSpacing(20)
        self.tieu_de = TieuDeTrang(self.TIEU_DE, self.MO_TA)
        self.than.addWidget(self.tieu_de)

    def lam_moi(self) -> None:
        """Nạp lại dữ liệu khi màn được mở."""


def do_combo_don_vi(o, kho: Kho, dong_dau: str | None = None, chon: int | None = None,
                    chien_si: bool = False) -> None:
    """Đổ cây đơn vị vào ``QComboBox`` (thụt lề theo cấp, dữ liệu = id). ``dong_dau``: dòng đầu dữ liệu None.
    ``chien_si``: bỏ đơn vị không có chiến sĩ (Ban chỉ huy)."""
    o.blockSignals(True)
    o.clear()
    if dong_dau:
        o.addItem(dong_dau, None)
    for d in kho.cay_don_vi():
        if chien_si and d["muc"] and not d["so_chien_si_tong"] and d["quan_so_tong"]:
            continue
        nhan = d["ten"] if d["muc"] == 0 else f"{d['ten']}  ({d['ky_hieu_day_du']})"
        o.addItem("      " * d["muc"] + nhan, d["id"])
    if chon is not None:
        i = o.findData(chon)
        if i >= 0:
            o.setCurrentIndex(i)
    o.blockSignals(False)
