"""Cửa sổ chính: thanh điều hướng bên trái (xanh lá mạ nhạt) + vùng màn hình bên phải."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget,
)

from quanlygoidien import __version__
from quanlygoidien.cau_hinh import TEN_PHAN_MEM
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.man_hinh import sap_co
from quanlygoidien.giao_dien.man_hinh.tong_quan import ManHinhTongQuan
from quanlygoidien.giao_dien.thanh_phan import NutDieuHuong

# (mã, nhãn, biểu tượng Lucide, lớp màn hình). Thêm phân hệ: thêm một dòng ở đây.
PHAN_HE = [
    ("tong_quan", "Tổng quan", "layout-dashboard", ManHinhTongQuan),
    ("buoi_goi", "Buổi gọi", "phone-call", sap_co.ManHinhBuoiGoi),
    ("lich_su", "Lịch sử cuộc gọi", "history", sap_co.ManHinhLichSu),
    ("quan_nhan", "Quân nhân", "users", sap_co.ManHinhQuanNhan),
    ("don_vi", "Đơn vị", "network", sap_co.ManHinhDonVi),
    ("thong_ke", "Thống kê", "chart-column", sap_co.ManHinhThongKe),
    ("cai_dat", "Cài đặt", "settings", sap_co.ManHinhCaiDat),
]


class CuaSoChinh(QMainWindow):
    def __init__(self, kho: Kho):
        super().__init__()
        self.kho = kho
        self.setWindowTitle(f"{TEN_PHAN_MEM} – {kho.ten_don_vi()}")
        self.setMinimumSize(1100, 680)

        goc = QWidget()
        self.setCentralWidget(goc)
        hang = QHBoxLayout(goc)
        hang.setContentsMargins(0, 0, 0, 0)
        hang.setSpacing(0)

        self.ngan_xep = QStackedWidget()
        self.man_hinh: dict[str, QWidget] = {}
        self.nut: dict[str, NutDieuHuong] = {}
        hang.addWidget(self._thanh_ben())
        hang.addWidget(self.ngan_xep, 1)
        self.mo("tong_quan")

    def _thanh_ben(self) -> QFrame:
        khung = QFrame()
        khung.setObjectName("thanhBen")
        khung.setFixedWidth(248)
        cot = QVBoxLayout(khung)
        cot.setContentsMargins(14, 22, 14, 18)
        cot.setSpacing(4)

        # Biểu trưng: ô cam bo góc + tên phần mềm (Lora) + tên đơn vị
        dau = QHBoxLayout()
        dau.setSpacing(10)
        logo = QLabel()
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(bieu_tuong.anh("phone-call", "#FFFFFF", 20, net=2))
        logo.setStyleSheet(f"background: {M.CAM}; border-radius: 10px;")
        dau.addWidget(logo)
        chu = QVBoxLayout()
        chu.setSpacing(0)
        ten = QLabel(TEN_PHAN_MEM)
        ten.setFont(phong_tieu_de(19))
        chu.addWidget(ten)
        self.nhan_don_vi = QLabel(self.kho.ten_don_vi())
        self.nhan_don_vi.setFont(phong(12))
        self.nhan_don_vi.setStyleSheet(f"color: {M.XANH_DAM};")
        chu.addWidget(self.nhan_don_vi)
        dau.addLayout(chu, 1)
        cot.addLayout(dau)
        cot.addSpacing(22)

        nhom = QButtonGroup(self)
        for so, (ma, nhan, ten_bt, lop) in enumerate(PHAN_HE, start=1):
            b = NutDieuHuong(nhan, ten_bt)
            b.setToolTip(f"{nhan}  (Ctrl+{so})")
            b.clicked.connect(lambda _=False, m=ma: self.mo(m))
            nhom.addButton(b)
            cot.addWidget(b)
            self.nut[ma] = b
            man = lop(self.kho)
            self.man_hinh[ma] = man
            self.ngan_xep.addWidget(man)
            QShortcut(QKeySequence(f"Ctrl+{so}"), self, activated=lambda m=ma: self.mo(m))
        cot.addStretch(1)

        chan = QLabel(f"Chạy offline trên máy này\nPhiên bản {__version__}")
        chan.setFont(phong(11.5, QFont.Weight.Medium))
        chan.setStyleSheet(f"color: {M.XANH}; padding-left: 6px;")
        cot.addWidget(chan)
        return khung

    def mo(self, ma: str) -> None:
        man = self.man_hinh[ma]
        self.nut[ma].setChecked(True)
        self.ngan_xep.setCurrentWidget(man)
        man.lam_moi()
