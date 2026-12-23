"""Lớp nền cho màn hình và màn "sắp có" dùng cho phân hệ chưa làm."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.thanh_phan import Chip, The, TieuDeTrang, TrangThaiTrong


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


class ManHinhSapCo(ManHinh):
    """Phân hệ chưa làm: nói rõ sẽ làm ở bước nào và gồm những gì."""

    BUOC = 2
    CHUC_NANG: list[str] = []
    BIEU_TUONG = "inbox"

    def __init__(self, kho: Kho, parent: QWidget | None = None):
        super().__init__(kho, parent)
        self.tieu_de.them_nut(Chip(f"Bước {self.BUOC}", "cam"))
        the = The()
        the.noi_dung.addWidget(TrangThaiTrong(
            self.BIEU_TUONG, "Phân hệ đang được xây dựng",
            f"Phần này sẽ làm ở bước {self.BUOC} theo kế hoạch. Các chức năng dự kiến:",
        ))
        danh_sach = QVBoxLayout()
        danh_sach.setSpacing(8)
        for cn in self.CHUC_NANG:
            hang = QHBoxLayout()
            hang.setSpacing(10)
            dau = QLabel()
            dau.setPixmap(bieu_tuong.anh("circle-check", M.XANH, 16))
            hang.addWidget(dau, 0, Qt.AlignmentFlag.AlignTop)
            chu = QLabel(cn)
            chu.setWordWrap(True)
            chu.setFont(phong(13.5))
            hang.addWidget(chu, 1)
            danh_sach.addLayout(hang)
        khung = QWidget()
        khung.setLayout(danh_sach)
        khung.setFixedWidth(560)  # rộng cố định: nhãn xuống dòng tính đúng chiều cao
        giua = QHBoxLayout()
        giua.addStretch(1)
        giua.addWidget(khung)
        giua.addStretch(1)
        the.noi_dung.addLayout(giua)
        the.noi_dung.addSpacing(16)
        self.than.addWidget(the)
        self.than.addStretch(1)
