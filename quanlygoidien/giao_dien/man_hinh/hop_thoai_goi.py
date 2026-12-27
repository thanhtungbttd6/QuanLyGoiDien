"""Hộp thoại theo dõi cuộc đang gọi và xem lại cuộc đã ghi. Chọn người gọi: ``hop_thoai_chon_goi.py``."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.hop_thoai import HopThoai, hoi_xac_nhan, nhan_tieu_de_truong
from quanlygoidien.giao_dien.man_hinh.may_goi import MatDongHo, ten_nguoi_nghe
from quanlygoidien.giao_dien.thanh_phan import nut
from quanlygoidien.nghiep_vu import so_dien_thoai
from quanlygoidien.nghiep_vu.danh_muc import KET_QUA_CUOC_GOI
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_thoi_luong


def _nhan(chu: str = "", co: float = 13, mau: str = M.CHU, dam=QFont.Weight.Normal) -> QLabel:
    n = QLabel(chu)
    n.setFont(phong(co, dam))
    n.setStyleSheet(f"color: {mau}; border: none;")
    return n


class HopThoaiDangGoi(HopThoai):
    """Máy bận: đồng hồ lớn, thêm giờ, ghi chú, kết thúc. ``viec`` = việc cán bộ chọn khi đóng
    (da_goi | khong_nghe_may | bo | rỗng = chỉ xem)."""

    da_them_gio = Signal()

    def __init__(self, cha, kho: Kho, cuoc: dict):
        super().__init__(cha, f"Máy {cuoc['may']} – đang gọi", "phone-call", "cam", rong=720)
        self.kho, self.cuoc = kho, dict(cuoc)
        self.viec = ""
        self._tu_mo = cuoc["ghi_chu"]
        hang = QHBoxLayout()
        hang.setSpacing(32)
        self.than.addLayout(hang)
        self.mat = MatDongHo(self.cuoc)
        hang.addWidget(self.mat)
        cot = QVBoxLayout()
        cot.setSpacing(4)
        cot.addStretch(1)
        ten = QLabel(cuoc["ho_ten"])
        ten.setFont(phong_tieu_de(26))
        cot.addWidget(ten)
        cot.addWidget(_nhan(f"gọi cho {ten_nguoi_nghe(cuoc)}", 15))
        cot.addWidget(_nhan(so_dien_thoai.dinh_dang(cuoc["so_dien_thoai"]), 20, M.CAM_DAM, QFont.Weight.DemiBold))
        bat_dau = datetime.fromisoformat(cuoc["bat_dau_luc"])
        self.n_gio = _nhan(f"Bắt đầu lúc {bat_dau:%H:%M}", 13, M.CHU_PHU)
        cot.addWidget(self.n_gio)
        if cuoc["che_do_dem"] == "dem_nguoc":
            them = QHBoxLayout()
            them.setSpacing(8)
            for phut in (1, 2, 5):
                b = nut(f"+{phut} phút", "phu")
                b.setAutoDefault(False)
                b.clicked.connect(lambda _=False, p=phut: self._them_gio(p))
                them.addWidget(b)
            them.addStretch(1)
            cot.addSpacing(8)
            cot.addLayout(them)
        cot.addSpacing(12)
        cot.addWidget(nhan_tieu_de_truong("Ghi chú (nếu có)"))
        self.o_ghi_chu = QLineEdit(cuoc["ghi_chu"])
        self.o_ghi_chu.setPlaceholderText("Ví dụ: gia đình có việc, cần theo dõi thêm")
        cot.addWidget(self.o_ghi_chu)
        cot.addStretch(1)
        hang.addLayout(cot, 1)

        nham = nut("Chọn nhầm, bỏ cuộc này", "nhe", "trash-2")
        khong = nut("Không nghe máy", "", "phone-missed")
        xong = nut("Kết thúc cuộc gọi", "chinh", "phone-off")
        xong.setMinimumHeight(44)
        self.chan.insertWidget(0, nham)
        self.them_nut(khong)
        self.them_nut(xong)
        for b in (nham, khong, xong):
            b.setAutoDefault(False)
        nham.clicked.connect(self._bo)
        khong.clicked.connect(lambda: self._xong("khong_nghe_may"))
        xong.clicked.connect(lambda: self._xong("da_goi"))
        self._nhip = QTimer(self, interval=250)
        self._nhip.timeout.connect(lambda: self.mat.chay(datetime.now()))
        self._nhip.start()

    def _them_gio(self, phut: int) -> None:
        self.kho.cong_thoi_gian(self.cuoc["id"], phut * 60)
        self.cuoc["thoi_luong_cho_phep"] += phut * 60
        self.mat.cuoc = self.cuoc
        self.mat.chay(datetime.now())
        self.da_them_gio.emit()

    def done(self, ket_qua: int) -> None:
        self._nhip.stop()
        if self.viec != "bo" and self.o_ghi_chu.text().strip() != self._tu_mo:
            self.kho.dat_ghi_chu_cuoc(self.cuoc["id"], self.o_ghi_chu.text())
        super().done(ket_qua)

    def _xong(self, viec: str) -> None:
        self.viec = viec
        self.accept()

    def _bo(self) -> None:
        if hoi_xac_nhan(self, "Bỏ cuộc gọi này?", "Cuộc gọi sẽ không được ghi vào sổ.", "Bỏ cuộc gọi", nguy_hiem=True):
            self._xong("bo")


class HopThoaiCuocDaGhi(HopThoai):
    """Xem một dòng sổ của buổi: sửa ghi chú, xoá nếu ghi nhầm."""

    def __init__(self, cha, kho: Kho, cuoc: dict):
        super().__init__(cha, cuoc["ho_ten"], "phone", "xanh", rong=480)
        self.kho, self.cuoc = kho, cuoc
        bat_dau = datetime.fromisoformat(cuoc["bat_dau_luc"])
        ket_qua = (dinh_dang_thoi_luong(cuoc["thoi_luong"]) if cuoc["ket_qua"] == "da_goi"
                   else KET_QUA_CUOC_GOI[cuoc["ket_qua"]])
        self.than.addWidget(_nhan(f"{ten_nguoi_nghe(cuoc)}  ·  {so_dien_thoai.dinh_dang(cuoc['so_dien_thoai'])}", 14))
        may = f"Máy {cuoc['may']}  ·  " if cuoc["may"] else ""
        self.than.addWidget(_nhan(f"{may}Bắt đầu {bat_dau:%H:%M}  ·  {ket_qua}", 14, M.CHU_PHU))
        self.than.addWidget(nhan_tieu_de_truong("Ghi chú"))
        self.o_ghi_chu = QLineEdit(cuoc["ghi_chu"])
        self.than.addWidget(self.o_ghi_chu)
        xoa = nut("Xoá khỏi sổ", "nhe", "trash-2")
        xoa.setAutoDefault(False)
        xoa.clicked.connect(self._xoa)
        self.chan.insertWidget(0, xoa)
        self.them_nut(nut("Lưu", "chinh", "check")).clicked.connect(self._luu)

    def _luu(self) -> None:
        self.kho.dat_ghi_chu_cuoc(self.cuoc["id"], self.o_ghi_chu.text())
        self.accept()

    def _xoa(self) -> None:
        if hoi_xac_nhan(self, "Xoá cuộc gọi này?", "Cuộc gọi sẽ bị bỏ khỏi sổ và khỏi thống kê. Không hoàn tác được.",
                        "Xoá cuộc gọi", nguy_hiem=True):
            self.kho.xoa_cuoc_goi(self.cuoc["id"])
            self.accept()
