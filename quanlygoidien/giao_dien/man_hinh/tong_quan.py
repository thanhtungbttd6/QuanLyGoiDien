"""Tổng quan: các con số của tuần hiện tại. Bước 1 hiện khung và số thật từ CSDL (đang trống)."""

from __future__ import annotations

from datetime import date

from PySide6.QtWidgets import QGridLayout, QHBoxLayout

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh
from quanlygoidien.giao_dien.thanh_phan import The, TheChiSo, TrangThaiTrong, nut
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_ngay, dinh_dang_thoi_luong_chu, tuan_chua


class ManHinhTongQuan(ManHinh):
    TIEU_DE = "Tổng quan"

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self.nut_buoi_moi = self.tieu_de.them_nut(nut("Tạo buổi gọi", "chinh", "plus"))

        luoi = QGridLayout()
        luoi.setHorizontalSpacing(16)
        luoi.setVerticalSpacing(16)
        self.the_quan_so = TheChiSo("Quân số", "users", "xanh")
        self.the_cuoc_goi = TheChiSo("Cuộc gọi tuần này", "phone-call", "cam")
        self.the_thoi_gian = TheChiSo("Thời gian gọi tuần này", "timer", "xanh")
        self.the_chua_goi = TheChiSo("Chưa được gọi tuần này", "phone-missed", "ho_phach")
        for i, the in enumerate((self.the_quan_so, self.the_cuoc_goi, self.the_thoi_gian, self.the_chua_goi)):
            luoi.addWidget(the, 0, i)
        self.than.addLayout(luoi)

        hang = QHBoxLayout()
        hang.setSpacing(16)
        the_buoi = The("Buổi gọi gần đây")
        the_buoi.noi_dung.addWidget(TrangThaiTrong(
            "calendar-days", "Chưa có buổi gọi nào",
            "Mỗi tối giờ đọc báo, xem tin, tạo một buổi gọi để ghi lại các cuộc gọi của chiến sĩ.",
        ))
        hang.addWidget(the_buoi, 3)
        the_chu_y = The("Cần chú ý")
        the_chu_y.noi_dung.addWidget(TrangThaiTrong(
            "bell", "Chưa có gì cần chú ý",
            "Danh sách chiến sĩ lâu ngày chưa được gọi sẽ hiện ở đây.",
        ))
        hang.addWidget(the_chu_y, 2)
        self.than.addLayout(hang)
        self.than.addStretch(1)
        self.lam_moi()

    def lam_moi(self) -> None:
        hom_nay = date.today()
        dau, cuoi = tuan_chua(hom_nay)
        self.tieu_de.mo_ta.setText(
            f"{self.kho.ten_don_vi()}  ·  {dinh_dang_ngay(hom_nay)}  ·  tuần {dau:%d/%m} – {cuoi:%d/%m}"
        )
        self.tieu_de.mo_ta.show()
        so = self.kho.so_lieu_tong_quan(hom_nay)
        self.the_quan_so.dat(so["quan_so"], f"{so['nguoi_than']} số người thân đã đăng ký")
        self.the_cuoc_goi.dat(so["cuoc_goi_tuan"], f"trong {so['buoi_goi_tuan']} buổi gọi")
        self.the_thoi_gian.dat(dinh_dang_thoi_luong_chu(so["thoi_luong_tuan"]), "tổng thời lượng các cuộc gọi")
        self.the_chua_goi.dat(so["chua_goi_tuan"], f"{so['da_goi_tuan']} chiến sĩ đã gọi")
