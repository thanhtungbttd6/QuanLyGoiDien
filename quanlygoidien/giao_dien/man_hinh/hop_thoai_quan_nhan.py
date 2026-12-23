"""Hộp thoại thêm / sửa hồ sơ quân nhân kèm danh bạ người thân."""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QRadioButton, QVBoxLayout, QWidget,
)

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import HopThoai, bao_loi, nhan_tieu_de_truong
from quanlygoidien.giao_dien.man_hinh.co_so import do_combo_don_vi
from quanlygoidien.giao_dien.thanh_phan import NutBieuTuong, nut
from quanlygoidien.nghiep_vu import so_dien_thoai
from quanlygoidien.nghiep_vu.danh_muc import CAP_BAC, CHUC_VU, QUAN_HE, TRANG_THAI_QUAN_NHAN
from quanlygoidien.nghiep_vu.quan_nhan import hien_thi_thang_nam


class DongNguoiThan(QWidget):
    def __init__(self, hop: "HopThoaiQuanNhan", nt: dict | None = None):
        super().__init__()
        self.id = (nt or {}).get("id")
        hang = QHBoxLayout(self)
        hang.setContentsMargins(0, 0, 0, 0)
        hang.setSpacing(8)
        self.quan_he = QComboBox()
        for ma, nhan in QUAN_HE.items():
            self.quan_he.addItem(nhan, ma)
        self.quan_he.setCurrentIndex(max(0, self.quan_he.findData((nt or {}).get("quan_he", "me"))))
        self.quan_he.setFixedWidth(150)
        hang.addWidget(self.quan_he)
        self.ho_ten = QLineEdit((nt or {}).get("ho_ten", ""))
        self.ho_ten.setPlaceholderText("Họ tên người thân (không bắt buộc)")
        hang.addWidget(self.ho_ten, 1)
        self.so = QLineEdit(so_dien_thoai.dinh_dang((nt or {}).get("so_dien_thoai", "")))
        self.so.setPlaceholderText("Số điện thoại")
        self.so.setFixedWidth(150)
        self.so.editingFinished.connect(self._kiem_so)
        hang.addWidget(self.so)
        self.chinh = QRadioButton("Liên hệ chính")
        self.chinh.setChecked(bool((nt or {}).get("lien_he_chinh")))
        hop.nhom_chinh.addButton(self.chinh)
        hang.addWidget(self.chinh)
        xoa = NutBieuTuong("trash-2", "Bỏ người thân này", xoa=True)
        xoa.clicked.connect(lambda: hop.bo_nguoi_than(self))
        hang.addWidget(xoa)

    def _kiem_so(self) -> None:
        chu = self.so.text().strip()
        sai = bool(chu) and not so_dien_thoai.hop_le(chu)
        self.so.setProperty("loi", "true" if sai else "false")
        self.so.style().unpolish(self.so)
        self.so.style().polish(self.so)
        if chu and not sai:
            self.so.setText(so_dien_thoai.dinh_dang(chu))

    def gia_tri(self) -> dict:
        return {"id": self.id, "quan_he": self.quan_he.currentData(), "ho_ten": self.ho_ten.text(),
                "so_dien_thoai": self.so.text(), "lien_he_chinh": self.chinh.isChecked()}


class HopThoaiQuanNhan(HopThoai):
    def __init__(self, cha, kho: Kho, quan_nhan_id: int | None = None, don_vi_id: int | None = None):
        sua = quan_nhan_id is not None
        super().__init__(cha, "Sửa hồ sơ quân nhân" if sua else "Thêm quân nhân", "user-round", "cam", rong=760)
        self.kho, self.quan_nhan_id = kho, quan_nhan_id
        qn = kho.lay_quan_nhan(quan_nhan_id) if sua else {}
        luoi = QGridLayout()
        luoi.setHorizontalSpacing(14)
        luoi.setVerticalSpacing(5)

        self.o_ho_ten = QLineEdit(qn.get("ho_ten", ""))
        self.o_ho_ten.setPlaceholderText("Ví dụ: Nguyễn Văn An")
        self.o_cap_bac = QComboBox()
        self.o_cap_bac.addItem("—", "")
        for ma, nhan, kh in CAP_BAC:
            self.o_cap_bac.addItem(f"{nhan} ({kh})", ma)
        cb = qn.get("cap_bac", "")
        if cb and self.o_cap_bac.findData(cb) < 0:
            self.o_cap_bac.addItem(cb, cb)  # cấp bậc lạ từ file Excel
        self.o_cap_bac.setCurrentIndex(max(0, self.o_cap_bac.findData(cb)))
        self.o_chuc_vu = QComboBox()
        self.o_chuc_vu.setEditable(True)
        self.o_chuc_vu.addItems(CHUC_VU)
        self.o_chuc_vu.setCurrentText(qn.get("chuc_vu", "cs" if not sua else ""))
        self.o_don_vi = QComboBox()
        do_combo_don_vi(self.o_don_vi, kho, chon=qn.get("don_vi_id", don_vi_id))
        self.o_nhap_ngu = QLineEdit(hien_thi_thang_nam(qn.get("ngay_nhap_ngu")))
        self.o_nhap_ngu.setPlaceholderText("02/2025")
        self.o_que = QLineEdit(qn.get("que_quan", ""))
        self.o_que.setPlaceholderText("Xã / phường, tỉnh")
        self.o_trang_thai = QComboBox()
        for ma, nhan in TRANG_THAI_QUAN_NHAN.items():
            self.o_trang_thai.addItem(nhan, ma)
        self.o_trang_thai.setCurrentIndex(max(0, self.o_trang_thai.findData(qn.get("trang_thai", "dang_cong_tac"))))
        self.o_ghi_chu = QLineEdit(qn.get("ghi_chu", ""))

        o = [("Họ và tên *", self.o_ho_ten, 0, 0, 2), ("Đơn vị *", self.o_don_vi, 0, 2, 2),
             ("Cấp bậc", self.o_cap_bac, 2, 0, 1), ("Chức vụ", self.o_chuc_vu, 2, 1, 1),
             ("Nhập ngũ (tháng/năm)", self.o_nhap_ngu, 2, 2, 1), ("Trạng thái", self.o_trang_thai, 2, 3, 1),
             ("Quê quán", self.o_que, 4, 0, 2), ("Ghi chú", self.o_ghi_chu, 4, 2, 2)]
        for nhan, w, hang, cot, rong in o:
            luoi.addWidget(nhan_tieu_de_truong(nhan), hang, cot, 1, rong)
            luoi.addWidget(w, hang + 1, cot, 1, rong)
        for c in range(4):
            luoi.setColumnStretch(c, 1)
        self.than.addLayout(luoi)

        dau_nt = QHBoxLayout()
        nhan_nt = QLabel("Người thân")
        nhan_nt.setFont(phong(15, QFont.Weight.DemiBold))
        nhan_nt.setStyleSheet("border: none;")
        dau_nt.addWidget(nhan_nt)
        goi_y = QLabel("Số được phép gọi về; liên hệ chính được chọn sẵn khi ghi cuộc gọi.")
        goi_y.setFont(phong(12))
        goi_y.setStyleSheet(f"color: {M.CHU_MO}; border: none;")
        dau_nt.addWidget(goi_y, 1)
        them = nut("Thêm người thân", "phu", "user-plus")
        them.clicked.connect(lambda: self.them_nguoi_than())
        dau_nt.addWidget(them)
        self.than.addSpacing(6)
        self.than.addLayout(dau_nt)
        self.nhom_chinh = QButtonGroup(self)
        self.ds_nt = QVBoxLayout()
        self.ds_nt.setSpacing(6)
        self.than.addLayout(self.ds_nt)
        self._dong_nt: list[DongNguoiThan] = []
        for nt in qn.get("nguoi_than", []):
            self.them_nguoi_than(nt)
        if not self._dong_nt:
            self.them_nguoi_than()

        self.them_nut(nut("Huỷ", "nhe")).clicked.connect(self.reject)
        luu = self.them_nut(nut("Lưu hồ sơ", "chinh", "check"))
        luu.clicked.connect(self.luu)
        self.o_ho_ten.setFocus()

    def them_nguoi_than(self, nt: dict | None = None) -> None:
        d = DongNguoiThan(self, nt)
        if not self._dong_nt and not nt:
            d.chinh.setChecked(True)
        self._dong_nt.append(d)
        self.ds_nt.addWidget(d)
        if nt is None and self.isVisible():
            d.so.setFocus()

    def bo_nguoi_than(self, d: DongNguoiThan) -> None:
        self._dong_nt.remove(d)
        self.nhom_chinh.removeButton(d.chinh)
        d.deleteLater()

    def luu(self) -> None:
        du_lieu = {"ho_ten": self.o_ho_ten.text(), "cap_bac": self.o_cap_bac.currentData(),
                   "chuc_vu": self.o_chuc_vu.currentText(), "don_vi_id": self.o_don_vi.currentData(),
                   "ngay_nhap_ngu": self.o_nhap_ngu.text(), "que_quan": self.o_que.text(),
                   "trang_thai": self.o_trang_thai.currentData(), "ghi_chu": self.o_ghi_chu.text()}
        try:
            self.quan_nhan_id = self.kho.luu_quan_nhan(du_lieu, [d.gia_tri() for d in self._dong_nt],
                                                       self.quan_nhan_id)
        except ValueError as loi:
            bao_loi(self, "Chưa lưu được", str(loi))
            return
        self.ho_ten_da_luu = self.kho.lay_quan_nhan(self.quan_nhan_id)["ho_ten"]
        self.accept()

