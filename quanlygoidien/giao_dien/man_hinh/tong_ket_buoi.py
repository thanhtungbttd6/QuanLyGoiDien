"""Tổng kết một buổi gọi đã kết thúc: mấy đồng chí đã gọi, đơn vị nào còn thiếu, ai chưa được gọi."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import hieu_ung
from quanlygoidien.giao_dien.bieu_do import BieuDoNgang, Muc
from quanlygoidien.giao_dien.chu_de import phong
from quanlygoidien.giao_dien.danh_sach_nguoi import DanhSachNguoi, Dong
from quanlygoidien.giao_dien.hop_thoai import bao_loi
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh
from quanlygoidien.giao_dien.man_hinh.hop_thoai_goi import HopThoaiCuocDaGhi
from quanlygoidien.giao_dien.man_hinh.may_goi import ten_nguoi_nghe
from quanlygoidien.giao_dien.man_hinh.xuat_bao_cao import HopThoaiXuatBaoCao
from quanlygoidien.giao_dien.thanh_phan import The, TheChiSo, TrangThaiTrong, nut
from quanlygoidien.nghiep_vu.buoi_goi import khung_gio, mo_lai_duoc
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_ngay, dinh_dang_thoi_luong
from quanlygoidien.nghiep_vu.thong_ke_ky import dong_don_vi, ky_buoi

SO_GHI_CHU = 4


class ManHinhTongKetBuoi(ManHinh):
    TIEU_DE = "Buổi gọi"
    MO_TA = " "
    quay_lai = Signal()
    da_mo_lai = Signal(int)

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self.buoi: dict | None = None
        self._ds: list[dict] = []
        self._so: list[dict] = []
        self.than.setSpacing(16)
        self.tieu_de.them_nut(nut("Danh sách buổi", "nhe", "arrow-left")).clicked.connect(self.quay_lai)
        self.nut_mo_lai = self.tieu_de.them_nut(nut("Mở lại để ghi thêm", "", "play"))
        self.nut_mo_lai.clicked.connect(self._mo_lai)
        self.nut_xuat = self.tieu_de.them_nut(nut("Xuất báo cáo", "chinh", "file-down"))
        self.nut_xuat.clicked.connect(
            lambda: HopThoaiXuatBaoCao(self.window(), self.kho, ky_buoi(self.buoi)).exec())

        so = QHBoxLayout()
        so.setSpacing(16)
        self.s_da = TheChiSo("Đã gọi về nhà", "phone-call", "xanh")
        self.s_chua = TheChiSo("Chưa được gọi", "phone-missed", "ho_phach")
        self.s_tb = TheChiSo("Bình quân mỗi cuộc", "timer", "cam")
        for s in (self.s_da, self.s_chua, self.s_tb):
            so.addWidget(s, 1)
        self.than.addLayout(so)

        hang = QHBoxLayout()
        hang.setSpacing(16)
        trai = QVBoxLayout()
        trai.setSpacing(16)
        the = The("Từng đơn vị", le=18)
        self.b_don_vi = BieuDoNgang(rong_nhan=140, rong_so=60, cao_dong=42)
        the.noi_dung.addWidget(self.b_don_vi)
        trai.addWidget(the)
        self.the_ghi_chu = The("Ghi chú trong buổi", le=18)
        self.ghi_chu = QLabel()
        self.ghi_chu.setFont(phong(14))
        self.ghi_chu.setTextFormat(Qt.TextFormat.PlainText)
        self.ghi_chu.setWordWrap(True)
        self.the_ghi_chu.noi_dung.addWidget(self.ghi_chu)
        trai.addWidget(self.the_ghi_chu)
        trai.addStretch(1)
        hang.addLayout(trai, 1)
        hang.addWidget(self._khung_danh_sach(), 1)
        self.than.addLayout(hang, 1)

    def _khung_danh_sach(self) -> QWidget:
        the = The(le=14)
        hang = QHBoxLayout()
        hang.setSpacing(2)
        self._nhom = QButtonGroup(self)
        self.nut_loc: dict[str, QPushButton] = {}
        for ma in ("chua", "da"):
            b = nut("", "the_loc")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False: self._ve_danh_sach())
            self._nhom.addButton(b)
            self.nut_loc[ma] = b
            hang.addWidget(b)
        self.nut_loc["chua"].setChecked(True)
        hang.addStretch(1)
        the.noi_dung.addLayout(hang)
        self.ds_chua = DanhSachNguoi([120])
        self.ds_da = DanhSachNguoi([70], "pencil")
        self.ds_da.itemClicked.connect(lambda _o: self._xem_cuoc())
        self.trong = TrangThaiTrong("circle-check", "Không có ai trong mục này")
        self.ngan = QStackedWidget()
        self.ngan.setMinimumHeight(400)
        for w in (self.ds_chua, self.ds_da, self.trong):
            self.ngan.addWidget(w)
        the.noi_dung.addWidget(self.ngan, 1)
        return the

    def nap(self, buoi_id: int) -> None:
        if not self.buoi or self.buoi["id"] != buoi_id:
            self.nut_loc["chua"].setChecked(True)
        self.buoi = self.kho.lay_buoi_goi(buoi_id)
        self.lam_moi()

    def lam_moi(self) -> None:
        if not self.buoi:
            return
        self.buoi = b = self.kho.lay_buoi_goi(self.buoi["id"])
        self._ds = self.kho.theo_doi_buoi(b["id"])
        self._so = self.kho.cuoc_goi_cua_buoi(b["id"])[::-1]        # gọi trước ở trên
        dau, cuoi = khung_gio(b)
        self.tieu_de.tieu_de.setText(b["ten"])
        self.tieu_de.mo_ta.setText(f"{dinh_dang_ngay(dau.date())}  ·  {dau:%H:%M} – {cuoi:%H:%M}  ·  đã kết thúc")
        self.nut_mo_lai.setVisible(mo_lai_duoc(b, date.today()))

        tong = len(self._ds)
        da = [q for q in self._ds if q["buoi_nay"][0]]
        khong = sum(1 for q in self._ds if q["nhom"] == "goi_lai")
        self.s_da.dat(f"{len(da)}/{tong}", f"{len(da) / tong:.0%} quân số" if tong else "")
        self.s_chua.dat(tong - len(da), f"trong đó {khong} đồng chí gọi nhưng gia đình không nghe máy" if khong else "đồng chí")
        self.s_tb.dat(dinh_dang_thoi_luong(b["tong_giay"] / b["so_cuoc"]) if b["so_cuoc"] else "—", f"{b['so_cuoc']} cuộc gọi")

        cay = self.kho.cay_don_vi()
        thu_tu = {d["id"]: i for i, d in enumerate(cay)}
        self._ds.sort(key=lambda q: (q["nhom"] != "goi_lai", thu_tu[q["don_vi_id"]]))    # không nghe máy lên đầu, rồi theo đơn vị
        muc = []
        for d in dong_don_vi(cay, None):
            qs = sum(1 for q in self._ds if q["don_vi_id"] in d.don_vi)
            if qs:
                n = sum(1 for q in da if q["don_vi_id"] in d.don_vi)
                muc.append(Muc(d.ten, n, f"{n}/{qs}", f"<b>{d.ten}</b><br>{n}/{qs} đồng chí đã gọi", toi_da=qs))
        self.b_don_vi.dat(muc)
        ghi = [f"{c['ho_ten']}: {c['ghi_chu']}" for c in self._so if c["ghi_chu"]]
        self.the_ghi_chu.setVisible(bool(ghi))
        self.ghi_chu.setText("\n".join(ghi[:SO_GHI_CHU]) + (f"\nvà {len(ghi) - SO_GHI_CHU} ghi chú khác" if len(ghi) > SO_GHI_CHU else ""))
        self._ve_danh_sach()

    def _ve_danh_sach(self) -> None:
        chua = [q for q in self._ds if not q["buoi_nay"][0]]
        self.nut_loc["chua"].setText(f"Chưa được gọi  {len(chua)}")
        self.nut_loc["da"].setText(f"Đã gọi  {len(self._ds) - len(chua)}")
        if self.nut_loc["chua"].isChecked():
            khung = self.ds_chua
            dong = [Dong(q["id"], q["ho_ten"], q["ky_hieu_don_vi"],
                         cot=[("Không nghe máy", "", "ho_phach") if q["khong_nghe_luc"] else ("", "", "xam")]) for q in chua]
        else:
            khung = self.ds_da
            don_vi = {q["id"]: q["ky_hieu_don_vi"] for q in self._ds}
            dong = [Dong(c["id"], c["ho_ten"], " · ".join(x for x in (don_vi.get(c["quan_nhan_id"]), ten_nguoi_nghe(c)) if x),
                         cot=[(dinh_dang_thoi_luong(c["thoi_luong"]), "", "xanh")], goi_y=c["ghi_chu"])
                    for c in self._so if c["ket_qua"] == "da_goi"]
        khung.dat(dong)
        self.ngan.setCurrentWidget(khung if dong else self.trong)

    def _xem_cuoc(self) -> None:
        ma = self.ds_da.ma_dang_chon()
        self.ds_da.setCurrentItem(None)
        cuoc = next((c for c in self._so if c["id"] == ma), None)
        if cuoc and HopThoaiCuocDaGhi(self.window(), self.kho, cuoc).exec():
            self.lam_moi()

    def _mo_lai(self) -> None:
        try:
            self.kho.mo_lai_buoi(self.buoi["id"])
        except ValueError as loi:
            bao_loi(self.window(), "Chưa mở lại được", str(loi))
            return
        self.da_mo_lai.emit(self.buoi["id"])
        hieu_ung.thong_bao(self.window(), "thong_tin", "Đã mở lại buổi gọi")
