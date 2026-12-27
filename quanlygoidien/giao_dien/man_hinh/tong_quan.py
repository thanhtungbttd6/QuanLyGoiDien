"""Tổng quan: các con số của tuần hiện tại, buổi gọi gần đây, chiến sĩ cần chú ý."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh
from quanlygoidien.giao_dien.thanh_phan import The, TheChiSo, TrangThaiTrong, nut
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_ngay, dinh_dang_phut, tuan_chua


class ManHinhTongQuan(ManHinh):
    TIEU_DE = "Tổng quan"
    tao_buoi = Signal()
    mo_buoi = Signal(int)
    xem_chien_si = Signal(int)

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self.nut_buoi_moi = self.tieu_de.them_nut(nut("Tạo buổi gọi", "chinh", "plus"))
        self.nut_buoi_moi.clicked.connect(self.tao_buoi)

        luoi = QGridLayout()
        luoi.setHorizontalSpacing(16)
        luoi.setVerticalSpacing(16)
        self.the_quan_so = TheChiSo("Chiến sĩ", "users", "xanh")
        self.the_cuoc_goi = TheChiSo("Cuộc gọi tuần này", "phone-call", "cam")
        self.the_buoi_truoc = TheChiSo("Chưa được gọi buổi trước", "history", "ho_phach")
        self.the_chua_goi = TheChiSo("Chưa được gọi tuần này", "phone-missed", "ho_phach")
        for i, the in enumerate((self.the_quan_so, self.the_cuoc_goi, self.the_buoi_truoc, self.the_chua_goi)):
            luoi.addWidget(the, 0, i)
        self.than.addLayout(luoi)

        hang = QHBoxLayout()
        hang.setSpacing(16)
        the_buoi = The("Buổi gọi gần đây")
        self.ds_buoi = QVBoxLayout()
        self.ds_buoi.setSpacing(4)
        the_buoi.noi_dung.addLayout(self.ds_buoi)
        the_buoi.noi_dung.addStretch(1)
        hang.addWidget(the_buoi, 3)
        the_chu_y = The("Cần quan tâm")
        self.ds_chu_y = QVBoxLayout()
        self.ds_chu_y.setSpacing(4)
        the_chu_y.noi_dung.addLayout(self.ds_chu_y)
        the_chu_y.noi_dung.addStretch(1)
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
        self.nut_buoi_moi.setText(" Về buổi đang gọi" if self.kho.buoi_dang_dien_ra() else " Tạo buổi gọi")
        self.the_quan_so.dat(so["quan_so"], "Đồng chí")
        self.the_cuoc_goi.dat(so["cuoc_goi_tuan"], f"Bình quân {dinh_dang_phut(so['binh_quan_giay_tuan'])}/đồng chí")
        truoc = self.kho.chua_goi_buoi_truoc()
        if truoc:
            self.the_buoi_truoc.dat(truoc["so_chua"], truoc["buoi"]["ten"])
            hieu_ung.dem_so(self.the_buoi_truoc.so, truoc["so_chua"])
        else:
            self.the_buoi_truoc.dat("—", "chưa có buổi gọi nào")
        self.the_chua_goi.dat(so["chua_goi_tuan"], f"{so['da_goi_tuan']} đồng chí đã gọi")
        for the, khoa in ((self.the_quan_so, "quan_so"), (self.the_cuoc_goi, "cuoc_goi_tuan"),
                          (self.the_chua_goi, "chua_goi_tuan")):
            hieu_ung.dem_so(the.so, so[khoa])
        self._do_buoi_goi()
        self._do_chu_y()

    @staticmethod
    def _xoa(bo_cuc: QVBoxLayout) -> None:
        while bo_cuc.count():
            w = bo_cuc.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()

    def _do_buoi_goi(self) -> None:
        self._xoa(self.ds_buoi)
        ds = self.kho.buoi_goi_gan_day(5)
        if not ds:
            self.ds_buoi.addWidget(TrangThaiTrong(
                "calendar-days", "Chưa có buổi gọi nào",
                "Mỗi tối giờ đọc báo, xem tin, tạo một buổi gọi để ghi lại các cuộc gọi của chiến sĩ."))
            return
        dong = [_DongDanhSach("calendar-days", "xanh", b["ten"],
                              f"{dinh_dang_ngay(date.fromisoformat(b['ngay']))} · {b['gio_bat_dau']}"
                              + (f" – {b['gio_ket_thuc']}" if b["gio_ket_thuc"] else ""),
                              "Đang diễn ra" if b["trang_thai"] == "dang_dien_ra" else f"{b['so_nguoi']} đồng chí")
                for b in ds]
        for d, b in zip(dong, ds):
            d.setCursor(Qt.CursorShape.PointingHandCursor)
            d.bam.connect(lambda ma=b["id"]: self.mo_buoi.emit(ma))
            self.ds_buoi.addWidget(d)
        hieu_ung.hien_lan_luot(dong, 260, 50)

    def _do_chu_y(self) -> None:
        self._xoa(self.ds_chu_y)
        ds = self.kho.can_chu_y(6)
        if not ds:
            self.ds_chu_y.addWidget(TrangThaiTrong(
                "heart-handshake", "Chưa có ai cần quan tâm", "Chiến sĩ lâu chưa gọi, gọi thưa hẳn đi hoặc có ghi chú sẽ hiện ở đây."))
            return
        dong = [_DongDanhSach("triangle-alert" if q["muc_quan_tam"] == "canh_bao" else "clock",
                              "do" if q["muc_quan_tam"] == "canh_bao" else "ho_phach",
                              q["ho_ten"], f"{q['ky_hieu_don_vi']} · {q['dau_hieu'][0].ngan}", "")
                for q in ds]
        for d, q in zip(dong, ds):
            d.setCursor(Qt.CursorShape.PointingHandCursor)
            d.bam.connect(lambda ma=q["id"]: self.xem_chien_si.emit(ma))
            self.ds_chu_y.addWidget(d)
        hieu_ung.hien_lan_luot(dong, 260, 50)


class _DongDanhSach(QFrame):
    """Dòng gọn: chip biểu tượng + tiêu đề / dòng phụ + chữ bên phải; rê chuột nền cam rất nhạt."""

    bam = Signal()
    _TONG = {"xanh": (M.XANH_NHAT, M.XANH_DAM), "ho_phach": (M.HO_PHACH_NHAT, M.HO_PHACH), "do": (M.DO_NHAT, M.DO)}

    def __init__(self, ten_bt: str, tong: str, tieu_de: str, phu: str, phai: str):
        super().__init__()
        self.setObjectName("dongDs")
        self.setStyleSheet(f"QFrame#dongDs {{ border-radius: 8px; }} QFrame#dongDs:hover {{ background: {M.CAM_NHAT_2}; }}")
        nen, mau = self._TONG[tong]
        h = QHBoxLayout(self)
        h.setContentsMargins(8, 6, 10, 6)
        h.setSpacing(12)
        chip = QLabel()
        chip.setFixedSize(32, 32)
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chip.setPixmap(bieu_tuong.anh(ten_bt, mau, 16))
        chip.setStyleSheet(f"background: {nen}; border-radius: 9px;")
        h.addWidget(chip)
        cot = QVBoxLayout()
        cot.setSpacing(0)
        t = QLabel(tieu_de)
        t.setFont(phong(15, QFont.Weight.Bold))
        cot.addWidget(t)
        p = QLabel(phu)
        p.setFont(phong(13))
        p.setStyleSheet(f"color: {M.CHU_PHU};")
        cot.addWidget(p)
        h.addLayout(cot, 1)
        r = QLabel(phai)
        r.setFont(phong(13, QFont.Weight.DemiBold))
        r.setStyleSheet(f"color: {mau};")
        h.addWidget(r)

    def mouseReleaseEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.bam.emit()
        super().mouseReleaseEvent(e)
