"""Cửa sổ chính: màn chào → (thanh điều hướng xanh lá mạ nhạt + vùng màn hình). Chuyển màn có hiện dần."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from quanlygoidien import __version__
from quanlygoidien.cau_hinh import TEN_PHAN_MEM
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import am_thanh, bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.hop_thoai import bao_loi
from quanlygoidien.giao_dien.man_hinh.buoi_dang_chay import HopThoaiTatPhanMem, TheBuoiDangChay
from quanlygoidien.giao_dien.man_hinh.buoi_goi import ManHinhBuoiGoi
from quanlygoidien.giao_dien.man_hinh.cai_dat import ManHinhCaiDat
from quanlygoidien.giao_dien.man_hinh.chao import ManHinhChao
from quanlygoidien.giao_dien.man_hinh.don_vi import ManHinhDonVi
from quanlygoidien.giao_dien.man_hinh.lich_su import ManHinhLichSu
from quanlygoidien.giao_dien.man_hinh.quan_nhan import ManHinhQuanNhan
from quanlygoidien.giao_dien.man_hinh.thong_ke import ManHinhThongKe
from quanlygoidien.giao_dien.man_hinh.tong_quan import ManHinhTongQuan
from quanlygoidien.giao_dien.thanh_phan import NutDieuHuong

# (mã, nhãn, biểu tượng Lucide, lớp màn hình). Thêm phân hệ: thêm một dòng ở đây.
PHAN_HE = [
    ("tong_quan", "Tổng quan", "layout-dashboard", ManHinhTongQuan),
    ("buoi_goi", "Buổi gọi", "phone-call", ManHinhBuoiGoi),
    ("lich_su", "Lịch sử cuộc gọi", "history", ManHinhLichSu),
    ("quan_nhan", "Quân nhân", "users", ManHinhQuanNhan),
    ("don_vi", "Đơn vị", "network", ManHinhDonVi),
    ("thong_ke", "Thống kê", "chart-column", ManHinhThongKe),
    ("cai_dat", "Cài đặt", "settings", ManHinhCaiDat),
]


class CuaSoChinh(QMainWindow):
    doi_so = Signal(str, bool)          # (sổ cần mở: that | mau, tạo lại sổ mẫu từ đầu)

    def __init__(self, kho: Kho, man_chao: bool = True):
        super().__init__()
        self.kho = kho
        am_thanh.dat_bat(kho.lay_thong_tin("am_thanh", "1") == "1")
        self._dat_tieu_de()
        self.setMinimumSize(1100, 680)

        self.ngoai = QStackedWidget()
        self.setCentralWidget(self.ngoai)
        self.chao = ManHinhChao(kho.ten_don_vi(), kho.so_lieu_tong_quan()["quan_so"], kho.la_mau)
        self.chao.bat_dau.connect(self.vao_phan_mem)
        self.ngoai.addWidget(self.chao)

        goc = QWidget()
        hang = QHBoxLayout(goc)
        hang.setContentsMargins(0, 0, 0, 0)
        hang.setSpacing(0)
        self.ngan_xep = QStackedWidget()
        self.man_hinh: dict[str, QWidget] = {}
        self.nut: dict[str, NutDieuHuong] = {}
        hang.addWidget(self._thanh_ben())
        hang.addWidget(self.ngan_xep, 1)
        self.ngoai.addWidget(goc)

        self.man_hinh["don_vi"].xem_quan_nhan.connect(self._xem_quan_nhan_don_vi)
        for ma in ("don_vi", "quan_nhan"):
            self.man_hinh[ma].da_thay_doi.connect(self._cap_nhat_don_vi)
        self.man_hinh["tong_quan"].tao_buoi.connect(self._tao_buoi)
        self.man_hinh["tong_quan"].mo_buoi.connect(self._mo_buoi)
        self.man_hinh["tong_quan"].xem_chien_si.connect(self._xem_chien_si)
        cai_dat = self.man_hinh["cai_dat"]
        cai_dat.da_doi_don_vi.connect(self._cap_nhat_don_vi)
        cai_dat.da_doi_am_thanh.connect(self._ve_nut_am)
        cai_dat.da_khoi_phuc.connect(self._sau_khoi_phuc)
        cai_dat.tao_lai_mau.connect(lambda: self._doi_so("mau", True))
        self.ma_dang_mo = ""
        self.the_buoi = TheBuoiDangChay(self)
        self.the_buoi.bam.connect(self._ve_buoi_dang_chay)
        self.ngoai.currentChanged.connect(lambda _i: self._cap_nhat_the_buoi())
        self.man_hinh["buoi_goi"].currentChanged.connect(lambda _i: self._cap_nhat_the_buoi())
        self._nhip = QTimer(self, interval=1000)
        self._nhip.timeout.connect(self._cap_nhat_the_buoi)
        self._nhip.start()
        if man_chao:
            self.ngoai.setCurrentWidget(self.chao)
        else:
            self.ngoai.setCurrentIndex(1)
            self.mo("tong_quan", hieu_ung_mo=False)

    def vao_phan_mem(self) -> None:
        am_thanh.phat("chao")
        self.ngoai.setCurrentIndex(1)
        hieu_ung.hien_dan(self.ngoai.currentWidget(), 380)
        self.mo("tong_quan", hieu_ung_mo=False)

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
        logo.setCursor(Qt.CursorShape.PointingHandCursor)
        logo.setToolTip("Về màn hình chào")
        logo.mousePressEvent = lambda _e: self.ngoai.setCurrentWidget(self.chao)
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

        chan = QHBoxLayout()
        chan.setSpacing(6)
        mau = self.kho.la_mau
        nhan = QLabel("Dữ liệu mẫu" if mau else f"Phiên bản {__version__}")
        nhan.setFont(phong(11.5, QFont.Weight.Medium))
        nhan.setStyleSheet(f"color: {M.CAM_DAM if mau else M.XANH}; padding-left: 6px;")
        chan.addWidget(nhan, 1)
        self.nut_so, self.nut_am = QPushButton(), QPushButton()
        for b in (self.nut_so, self.nut_am):
            b.setProperty("kieu", "bieu_tuong")
            b.setFixedSize(34, 34)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_so.setIcon(bieu_tuong.icon("database", M.CAM_DAM if mau else M.XANH, 16))
        self.nut_so.setToolTip("Về dữ liệu thật" if mau else "Xem dữ liệu mẫu")
        self.nut_so.setAccessibleName(self.nut_so.toolTip())
        self.nut_so.clicked.connect(lambda: self._doi_so("that" if self.kho.la_mau else "mau"))
        chan.addWidget(self.nut_so)
        self.nut_am.clicked.connect(self._doi_am_thanh)
        self._ve_nut_am()
        chan.addWidget(self.nut_am)
        cot.addLayout(chan)
        return khung

    def _ve_nut_am(self) -> None:
        bat = am_thanh.dang_bat()
        self.nut_am.setIcon(bieu_tuong.icon("volume-2" if bat else "volume-x", M.XANH_DAM, 18))
        self.nut_am.setToolTip("Tắt âm thanh" if bat else "Bật âm thanh")

    def _doi_am_thanh(self) -> None:
        bat = not am_thanh.dang_bat()
        am_thanh.dat_bat(bat)
        self.kho.dat_thong_tin("am_thanh", "1" if bat else "0")
        self._ve_nut_am()
        if self.ma_dang_mo == "cai_dat":
            self.man_hinh["cai_dat"].lam_moi()
        am_thanh.phat("thong_tin")

    def mo(self, ma: str, hieu_ung_mo: bool = True) -> None:
        man = self.man_hinh[ma]
        self.nut[ma].setChecked(True)
        if self.ma_dang_mo != ma:
            self.ngan_xep.setCurrentWidget(man)
            if hieu_ung_mo:
                hieu_ung.hien_dan(man, 220)
        self.ma_dang_mo = ma
        man.lam_moi()
        self._cap_nhat_the_buoi()

    # ---------- buổi đang diễn ra ----------
    def _cap_nhat_the_buoi(self) -> None:
        man = self.man_hinh["buoi_goi"]
        dang_xem = (self.ngoai.currentIndex() == 1 and self.ma_dang_mo == "buoi_goi"
                    and man.currentWidget() is man.dieu_hanh)
        self.the_buoi.cap_nhat(man.dieu_hanh, not dang_xem)

    def _ve_buoi_dang_chay(self) -> None:
        self.ngoai.setCurrentIndex(1)
        self._mo_buoi(self.man_hinh["buoi_goi"].dieu_hanh.buoi["id"])

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        if self.the_buoi.isVisible():
            self.the_buoi.dat_cho()

    # ---------- sổ thật / sổ mẫu ----------
    def _doi_so(self, loai: str, moi: bool = False) -> None:
        if self.kho.buoi_dang_dien_ra():
            bao_loi(self, "Đang có buổi gọi", "Hãy kết thúc buổi gọi đang diễn ra rồi mới chuyển dữ liệu.")
            return
        self.doi_so.emit(loai, moi)

    def _dat_tieu_de(self) -> None:
        self.setWindowTitle(f"{TEN_PHAN_MEM} – {self.kho.ten_don_vi()}" + (" – DỮ LIỆU MẪU" if self.kho.la_mau else ""))

    def _tao_buoi(self) -> None:
        self.mo("buoi_goi")
        self.man_hinh["buoi_goi"].tao_buoi()

    def _mo_buoi(self, buoi_id: int) -> None:
        self.man_hinh["buoi_goi"].mo_buoi(buoi_id)
        self.mo("buoi_goi")

    def closeEvent(self, e):  # noqa: N802
        """Buổi gọi chưa kết thúc: phải lưu hoặc huỷ rồi mới tắt được."""
        buoi = self.kho.buoi_dang_dien_ra() if self.isVisible() else None
        if buoi and not self._dong_buoi_truoc_khi_tat(buoi):
            e.ignore()
            return
        self._nhip.stop()
        super().closeEvent(e)

    def _dong_buoi_truoc_khi_tat(self, buoi: dict) -> bool:
        hop = HopThoaiTatPhanMem(self, buoi, len(self.kho.cuoc_dang_goi(buoi["id"])))
        hop.exec()
        try:
            if hop.viec == "luu":
                self.kho.luu_va_dong_buoi(buoi["id"])
            elif hop.viec == "huy":
                self.kho.huy_buoi(buoi["id"])
        except ValueError as loi:
            bao_loi(self, "Chưa đóng được buổi gọi", str(loi))
            return False
        return bool(hop.viec)

    def _xem_chien_si(self, quan_nhan_id: int) -> None:
        self.mo("lich_su")
        self.man_hinh["lich_su"].xem(quan_nhan_id)

    def _sau_khoi_phuc(self) -> None:
        self.man_hinh["buoi_goi"].nap_lai()
        am_thanh.dat_bat(self.kho.lay_thong_tin("am_thanh", "1") == "1")
        self._ve_nut_am()
        self._cap_nhat_don_vi()

    def _xem_quan_nhan_don_vi(self, don_vi_id: int) -> None:
        self.man_hinh["quan_nhan"].loc_don_vi(don_vi_id)
        self.mo("quan_nhan")

    def _cap_nhat_don_vi(self) -> None:
        self.nhan_don_vi.setText(self.kho.ten_don_vi())
        self._dat_tieu_de()
