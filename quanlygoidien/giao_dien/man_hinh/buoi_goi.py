"""Phân hệ Buổi gọi: danh sách các buổi, hộp thoại tạo / sửa buổi, chuyển sang màn điều hành hoặc màn tổng kết."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from PySide6.QtCore import Qt, QTime, Signal
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QSpinBox, QStackedWidget, QTimeEdit, QVBoxLayout, QWidget,
)

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import HopThoai, bao_loi, hoi_xac_nhan, nhan_tieu_de_truong
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh
from quanlygoidien.giao_dien.man_hinh.dieu_hanh import ManHinhDieuHanh
from quanlygoidien.giao_dien.man_hinh.tong_ket_buoi import ManHinhTongKetBuoi
from quanlygoidien.giao_dien.thanh_phan import Chip, NutBieuTuong, The, TrangThaiTrong, nut, o_bang, tao_bang
from quanlygoidien.nghiep_vu import buoi_goi as quy_tac
from quanlygoidien.nghiep_vu.danh_muc import TRANG_THAI_BUOI_GOI
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_ngay, dinh_dang_thoi_luong


class HopThoaiBuoiGoi(HopThoai):
    """Tên buổi, giờ bắt đầu, thời gian toàn buổi, thời gian mỗi cuộc."""

    def __init__(self, cha, kho: Kho, buoi: dict | None = None):
        super().__init__(cha, "Sửa buổi gọi" if buoi else "Tạo buổi gọi", "phone-call", "cam", rong=560)
        self.kho, self.buoi_id = kho, buoi["id"] if buoi else None
        luc = datetime.now()
        dau, cuoi = quy_tac.khung_gio(buoi) if buoi else (luc, None)
        self.ngay: date = dau.date()
        phut = int((cuoi - dau).total_seconds() // 60) if buoi else int(
            kho.lay_thong_tin("phut_toan_buoi", str(quy_tac.PHUT_TOAN_BUOI_MAC_DINH)))
        moi_cuoc = buoi["thoi_luong_cho_phep"] // 60 if buoi else int(
            kho.lay_thong_tin("phut_moi_cuoc", str(quy_tac.PHUT_MOI_CUOC_MAC_DINH)))

        self.than.addWidget(nhan_tieu_de_truong("Tên buổi gọi"))
        self.o_ten = QLineEdit(buoi["ten"] if buoi else quy_tac.goi_y_ten(luc))
        self.o_ten.setFont(phong(15))
        self.o_ten.selectAll()
        self.than.addWidget(self.o_ten)
        hang = QHBoxLayout()
        hang.setSpacing(14)
        self.o_gio = QTimeEdit(QTime(dau.hour, dau.minute))
        self.o_gio.setDisplayFormat("HH:mm")
        self.o_toan = self._o_phut(5, quy_tac.PHUT_TOAN_BUOI_TOI_DA, 5, phut)
        self.o_moi = self._o_phut(1, quy_tac.PHUT_MOI_CUOC_TOI_DA, 1, moi_cuoc)
        for nhan, o in (("Bắt đầu lúc", self.o_gio), ("Thời gian toàn buổi", self.o_toan),
                        ("Mỗi cuộc gọi", self.o_moi)):
            cot = QVBoxLayout()
            cot.setSpacing(5)
            cot.addWidget(nhan_tieu_de_truong(nhan))
            cot.addWidget(o)
            hang.addLayout(cot, 1)
        self.than.addLayout(hang)
        nhanh = QHBoxLayout()
        nhanh.setSpacing(6)
        n = QLabel("Chọn nhanh")
        n.setFont(phong(12.5))
        n.setStyleSheet(f"color: {M.CHU_PHU};")
        nhanh.addWidget(n)
        for p in (30, 45, 60, 90, 120):
            b = nut(f"{p} phút", "phu")
            b.setFont(phong(12.5))
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, x=p: self.o_toan.setValue(x))
            nhanh.addWidget(b)
        nhanh.addStretch(1)
        self.than.addLayout(nhanh)
        self.tom_tat = QLabel()
        self.tom_tat.setFont(phong(13))
        self.tom_tat.setStyleSheet(f"background: {M.XANH_NHAT}; color: {M.XANH_DAM}; border-radius: 8px; padding: 10px 14px;")
        self.than.addWidget(self.tom_tat)
        self.o_gio.timeChanged.connect(self._tom_tat)
        for o in (self.o_toan, self.o_moi):
            o.valueChanged.connect(self._tom_tat)
        self._tom_tat()
        self.them_nut(nut("Huỷ", "nhe")).clicked.connect(self.reject)
        luu = self.them_nut(nut("Lưu" if buoi else "Tạo và mở buổi gọi", "chinh", "check" if buoi else "play"))
        luu.setDefault(True)
        luu.clicked.connect(self.luu)
        self.o_ten.setFocus()

    @staticmethod
    def _o_phut(tu: int, den: int, buoc: int, gia_tri: int) -> QSpinBox:
        o = QSpinBox()
        o.setRange(tu, den)
        o.setSingleStep(buoc)
        o.setSuffix(" phút")
        o.setValue(gia_tri)
        return o

    def _tom_tat(self, *_) -> None:
        dau = datetime(2000, 1, 1, self.o_gio.time().hour(), self.o_gio.time().minute())
        cuoi = dau + timedelta(minutes=self.o_toan.value())
        self.tom_tat.setText(f"{dinh_dang_ngay(self.ngay)}, từ {dau:%H:%M} đến {cuoi:%H:%M}. "
                             f"Mỗi máy gọi được khoảng {self.o_toan.value() // self.o_moi.value()} cuộc.")

    def luu(self) -> None:
        du_lieu = {"ten": self.o_ten.text(), "ngay": self.ngay, "gio_bat_dau": self.o_gio.time().toString("HH:mm"),
                   "phut_toan_buoi": self.o_toan.value(), "phut_moi_cuoc": self.o_moi.value()}
        try:
            if self.buoi_id:
                self.kho.sua_buoi_goi(self.buoi_id, du_lieu)
            else:
                self.buoi_id = self.kho.tao_buoi_goi(du_lieu)
        except ValueError as loi:
            bao_loi(self, "Chưa lưu được buổi gọi", str(loi))
            return
        self.accept()


class ManHinhDanhSachBuoi(ManHinh):
    TIEU_DE = "Buổi gọi"
    MO_TA = "Mỗi tối giờ đọc báo, xem tin, tạo một buổi gọi rồi ghi cuộc gọi theo từng máy."
    SO_BUOI = 200
    mo = Signal(int)
    tao = Signal()

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self.nut_tao = self.tieu_de.them_nut(nut("Tạo buổi gọi", "chinh", "plus"))
        self.nut_tao.clicked.connect(self.tao)
        self.the = The(le=16)
        self.bang = tao_bang(["Buổi gọi", "Thời gian", "Đã gọi", "Bình quân mỗi cuộc", "Trạng thái", ""],
                             cot_gian=0)
        self.bang.verticalHeader().setDefaultSectionSize(48)
        for i, rong in ((1, 230), (2, 130), (3, 180), (4, 150), (5, 60)):
            self.bang.setColumnWidth(i, rong)
        self.bang.setMinimumHeight(480)
        self.bang.setWordWrap(False)
        self.bang.cellClicked.connect(lambda r, _c: self.mo.emit(self._ds[r]["id"]))
        self.trong = TrangThaiTrong("calendar-days", "Chưa có buổi gọi nào",
                                    "Tạo buổi đầu tiên: đặt tên, thời gian toàn buổi, rồi thêm các máy điện thoại.",
                                    "Tạo buổi gọi")
        self.trong.bam.connect(self.tao)
        self.the.noi_dung.addWidget(self.bang)
        self.the.noi_dung.addWidget(self.trong)
        self.than.addWidget(self.the, 1)
        self._ds: list[dict] = []

    def lam_moi(self) -> None:
        self._ds = self.kho.buoi_goi_gan_day(self.SO_BUOI)
        dang = self.kho.buoi_dang_dien_ra()
        self.nut_tao.setText(" Về buổi đang gọi" if dang else " Tạo buổi gọi")
        self.bang.setVisible(bool(self._ds))
        self.trong.setVisible(not self._ds)
        self.bang.setRowCount(len(self._ds))
        for r, b in enumerate(self._ds):
            dau, cuoi = quy_tac.khung_gio(b)
            for c, chu in enumerate((
                    b["ten"], f"{dinh_dang_ngay(dau.date(), False)}, {dau:%H:%M} – {cuoi:%H:%M}",
                    f"{b['so_nguoi']} đồng chí", dinh_dang_thoi_luong(b["tong_giay"] / b["so_cuoc"]) if b["so_cuoc"] else "—",
                    "", "")):
                self.bang.setItem(r, c, o_bang(chu, dam=c == 0))
            o = QWidget()
            h = QHBoxLayout(o)
            h.setContentsMargins(8, 0, 8, 0)
            h.addWidget(Chip(TRANG_THAI_BUOI_GOI[b["trang_thai"]], "cam" if b["trang_thai"] == "dang_dien_ra" else "xam"))
            h.addStretch(1)
            o.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.bang.setCellWidget(r, 4, o)
            if b["so_cuoc"] or b["trang_thai"] == "dang_dien_ra":
                self.bang.removeCellWidget(r, 5)
            else:
                xoa = NutBieuTuong("trash-2", "Xoá buổi chưa có cuộc gọi", xoa=True)
                xoa.clicked.connect(lambda _=False, x=b: self._xoa(x))
                self.bang.setCellWidget(r, 5, xoa)

    def _xoa(self, b: dict) -> None:
        if not hoi_xac_nhan(self, f"Xoá buổi \"{b['ten']}\"?", "Buổi này chưa có cuộc gọi nào.", "Xoá buổi",
                            nguy_hiem=True):
            return
        try:
            self.kho.xoa_buoi_goi(b["id"])
        except ValueError as loi:
            bao_loi(self, "Chưa xoá được", str(loi))
            return
        self.lam_moi()
        hieu_ung.thong_bao(self, "thanh_cong", "Đã xoá buổi gọi", b["ten"])


class ManHinhBuoiGoi(QStackedWidget):
    """Danh sách buổi → màn điều hành (buổi đang diễn ra) hoặc màn tổng kết (buổi đã kết thúc)."""

    def __init__(self, kho: Kho, parent=None):
        super().__init__(parent)
        self.kho = kho
        kho.don_cuoc_treo()
        kho.don_buoi_bo_quen()
        self.danh_sach = ManHinhDanhSachBuoi(kho)
        self.dieu_hanh = ManHinhDieuHanh(kho)    # buổi đang diễn ra: đồng hồ, âm báo luôn chạy
        self.tong_ket = ManHinhTongKetBuoi(kho)  # buổi đã kết thúc, mở xem không ảnh hưởng buổi đang diễn ra
        for w in (self.danh_sach, self.dieu_hanh, self.tong_ket):
            self.addWidget(w)
        self.danh_sach.mo.connect(self.mo_buoi)
        self.danh_sach.tao.connect(self.tao_buoi)
        for w in (self.dieu_hanh, self.tong_ket):
            w.quay_lai.connect(self._ve_danh_sach)
        self.dieu_hanh.sua_buoi.connect(self._sua)
        self.dieu_hanh.da_ket_thuc.connect(self.mo_buoi)
        self.tong_ket.da_mo_lai.connect(self.mo_buoi)
        dang = kho.buoi_dang_dien_ra()
        if dang:
            self.mo_buoi(dang["id"])   # đồng hồ và âm báo chạy cả khi cán bộ đang ở phân hệ khác

    def lam_moi(self) -> None:
        self.currentWidget().lam_moi()

    def nap_lai(self) -> None:
        """Sau khi khôi phục sổ từ bản sao lưu: quên buổi đang mở, nạp lại từ đầu."""
        self.kho.don_cuoc_treo()
        self.kho.don_buoi_bo_quen()
        for w in (self.dieu_hanh, self.tong_ket):
            w.buoi = None
        self._ve_danh_sach()
        dang = self.kho.buoi_dang_dien_ra()
        if dang:
            self.mo_buoi(dang["id"])

    def _ve_danh_sach(self) -> None:
        self.danh_sach.lam_moi()
        self.setCurrentWidget(self.danh_sach)

    def mo_buoi(self, buoi_id: int) -> None:
        dien_ra = self.kho.lay_buoi_goi(buoi_id)["trang_thai"] == "dang_dien_ra"
        man = self.dieu_hanh if dien_ra else self.tong_ket
        man.nap(buoi_id)
        self.setCurrentWidget(man)

    def tao_buoi(self) -> None:
        dang = self.kho.buoi_dang_dien_ra()
        if dang:
            self.mo_buoi(dang["id"])
            return
        hop = HopThoaiBuoiGoi(self.window(), self.kho)
        if hop.exec():
            self.mo_buoi(hop.buoi_id)
            hieu_ung.thong_bao(self, "thanh_cong", "Đã mở buổi gọi", "Bấm vào máy để gọi người được gợi ý."
                               if self.dieu_hanh.may else "Bấm Thêm Máy 1 để bắt đầu.")

    def _sua(self, buoi_id: int) -> None:
        if HopThoaiBuoiGoi(self.window(), self.kho, self.kho.lay_buoi_goi(buoi_id)).exec():
            self.dieu_hanh.nap(buoi_id)
