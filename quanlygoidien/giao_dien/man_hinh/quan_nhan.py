"""Phân hệ Quân nhân: danh sách STT · Họ tên (dòng nhắc thời gian gọi) · CB · CV · ĐV · thao tác sửa / xoá;
thêm, sửa hồ sơ kèm người thân; nhập Excel; tải biểu mẫu."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QStackedWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from quanlygoidien.du_lieu.excel import tao_bieu_mau
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import am_thanh, bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import bao_loi, hoi_xac_nhan
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh, do_combo_don_vi
from quanlygoidien.giao_dien.man_hinh.hop_thoai_quan_nhan import HopThoaiQuanNhan
from quanlygoidien.giao_dien.man_hinh.nhap_excel import HopThoaiNhapExcel
from quanlygoidien.giao_dien.thanh_phan import Chip, NutBieuTuong, The, TrangThaiTrong, nut, o_bang, tao_bang
from quanlygoidien.nghiep_vu.danh_muc import KY_HIEU_CAP_BAC, NHAN_CAP_BAC, TRANG_THAI_QUAN_NHAN

# mức đánh giá → (màu chữ, biểu tượng)
_MUC = {
    "on": (M.XANH_DAM, "phone"),
    "chu_y": (M.HO_PHACH, "clock"),
    "canh_bao": (M.DO, "triangle-alert"),
    "chua_co": (M.CHU_PHU, "phone-off"),
    "can_bo": (M.CHU_MO, "shield"),
}


class _OHoTen(QWidget):
    """Ô họ tên hai dòng: tên đậm + dòng nhắc thời gian gọi bình quân có biểu tượng màu theo mức."""

    def __init__(self, qn: dict):
        super().__init__()
        cot = QVBoxLayout(self)
        cot.setContentsMargins(10, 6, 6, 6)
        cot.setSpacing(2)
        ten = QLabel(qn["ho_ten"])
        ten.setFont(phong(15, QFont.Weight.Bold))
        cot.addWidget(ten)
        dg = qn["danh_gia"]
        mau, ten_bt = _MUC[dg.muc]
        hang = QHBoxLayout()
        hang.setSpacing(5)
        i = QLabel()
        i.setPixmap(bieu_tuong.anh(ten_bt, mau, 13))
        hang.addWidget(i)
        nhac = QLabel(dg.chu)
        nhac.setFont(phong(13))
        nhac.setStyleSheet(f"color: {mau};")
        hang.addWidget(nhac, 1)
        cot.addLayout(hang)
        self.setToolTip(dg.giai_thich + (f"\nĐã đăng ký {qn['so_nguoi_than']} số người thân."
                                          if qn["so_nguoi_than"] else "\nChưa đăng ký số người thân."))


class ManHinhQuanNhan(ManHinh):
    TIEU_DE = "Quân nhân"
    MO_TA = "Hồ sơ chiến sĩ và số điện thoại người thân. Chỉ chiến sĩ được tính vào gọi điện, cán bộ thì không."

    da_thay_doi = Signal()

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self.tieu_de.them_nut(nut("Tải biểu mẫu", "nhe", "file-down")).clicked.connect(self.tai_bieu_mau)
        self.tieu_de.them_nut(nut("Nhập Excel", "phu", "file-spreadsheet")).clicked.connect(self.nhap_excel)
        self.tieu_de.them_nut(nut("Thêm quân nhân", "chinh", "user-plus")).clicked.connect(self.them)

        the = The(le=16)
        loc = QHBoxLayout()
        loc.setSpacing(10)
        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Tìm theo họ tên, đơn vị, chức vụ…")
        self.o_tim.addAction(bieu_tuong.icon("search", M.CHU_MO, 16), QLineEdit.ActionPosition.LeadingPosition)
        self.o_tim.setClearButtonEnabled(True)
        self.o_tim.textChanged.connect(self.lam_moi)
        loc.addWidget(self.o_tim, 2)
        self.o_don_vi = QComboBox()
        self.o_don_vi.setMinimumWidth(230)
        self.o_don_vi.currentIndexChanged.connect(self.lam_moi)
        loc.addWidget(self.o_don_vi, 1)
        self.o_trang_thai = QComboBox()
        for ma, nhan in TRANG_THAI_QUAN_NHAN.items():
            self.o_trang_thai.addItem(nhan, ma)
        self.o_trang_thai.addItem("Tất cả trạng thái", None)
        self.o_trang_thai.currentIndexChanged.connect(self.lam_moi)
        loc.addWidget(self.o_trang_thai)
        the.noi_dung.addLayout(loc)
        self.hang_dem = QHBoxLayout()
        self.hang_dem.setSpacing(8)
        the.noi_dung.addLayout(self.hang_dem)

        self.ngan = QStackedWidget()
        self.bang = tao_bang(["STT", "Họ tên", "CB", "CV", "ĐV", ""], cot_gian=1)
        self.bang.verticalHeader().setDefaultSectionSize(60)
        for i, rong in ((0, 56), (2, 70), (3, 80), (4, 110), (5, 92)):
            self.bang.setColumnWidth(i, rong)
        self.bang.horizontalHeaderItem(2).setToolTip("Cấp bậc")
        self.bang.horizontalHeaderItem(3).setToolTip("Chức vụ")
        self.bang.horizontalHeaderItem(4).setToolTip("Đơn vị")
        self.bang.cellDoubleClicked.connect(lambda r, _c: self.sua(self._ds[r]["id"]))
        self.bang.setMinimumHeight(420)
        self.ngan.addWidget(self.bang)
        self.trong = TrangThaiTrong("users", "Chưa có quân nhân nào",
                                    "Thêm từng người, hoặc nhập cả danh sách từ file Excel (tải biểu mẫu ở góc trên).",
                                    "Nhập từ Excel")
        self.trong.bam.connect(self.nhap_excel)
        self.ngan.addWidget(self.trong)
        the.noi_dung.addWidget(self.ngan, 1)
        self.than.addWidget(the, 1)
        self._ds: list[dict] = []
        self._dang_nap = False

    def loc_don_vi(self, don_vi_id: int | None) -> None:
        """Mở danh sách lọc sẵn theo đơn vị (từ phân hệ Đơn vị)."""
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", don_vi_id)
        self.lam_moi()

    def lam_moi(self) -> None:
        if self._dang_nap:
            return
        self._dang_nap = True
        chon = self.o_don_vi.currentData()
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", chon)
        self._ds = self.kho.danh_sach_quan_nhan(self.o_don_vi.currentData(), self.o_tim.text(),
                                                self.o_trang_thai.currentData(), date.today())
        self._dang_nap = False
        self._do_bang()

    def _do_bang(self) -> None:
        b = self.bang
        b.setUpdatesEnabled(False)
        b.setRowCount(0)
        b.setRowCount(len(self._ds))
        for i, qn in enumerate(self._ds):
            stt = QTableWidgetItem(str(i + 1))
            stt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            stt.setForeground(M.q(M.CHU_PHU))
            b.setItem(i, 0, stt)
            b.setCellWidget(i, 1, _OHoTen(qn))
            cb = o_bang(KY_HIEU_CAP_BAC.get(qn["cap_bac"], qn["cap_bac"]))
            cb.setToolTip(NHAN_CAP_BAC.get(qn["cap_bac"], qn["cap_bac"]))
            b.setItem(i, 2, cb)
            b.setItem(i, 3, o_bang(qn["chuc_vu"]))
            b.setItem(i, 4, o_bang(qn["ky_hieu_don_vi"]))
            thao_tac = QWidget()
            h = QHBoxLayout(thao_tac)
            h.setContentsMargins(4, 0, 8, 0)
            h.setSpacing(4)
            sua = NutBieuTuong("pencil", "Sửa hồ sơ")
            sua.clicked.connect(lambda _=False, id_=qn["id"]: self.sua(id_))
            xoa = NutBieuTuong("trash-2", "Xoá hồ sơ", xoa=True)
            xoa.clicked.connect(lambda _=False, q=qn: self.xoa(q))
            h.addWidget(sua)
            h.addWidget(xoa)
            b.setCellWidget(i, 5, thao_tac)
        b.setUpdatesEnabled(True)
        self.ngan.setCurrentIndex(0 if self._ds or self.kho.dem_quan_nhan() else 1)

        while self.hang_dem.count():
            w = self.hang_dem.takeAt(0).widget()
            if w:
                w.deleteLater()
        dem = {m: sum(1 for q in self._ds if q["danh_gia"].muc == m) for m in _MUC}
        n = QLabel(f"{len(self._ds)} quân nhân")
        n.setFont(phong(13, QFont.Weight.DemiBold))
        self.hang_dem.addWidget(n)
        for muc, chu, tong in (("on", "gọi đều", "xanh"), ("chu_y", "cần chú ý", "ho_phach"),
                               ("canh_bao", "lâu chưa gọi", "do"), ("chua_co", "chưa có cuộc gọi", "xam"), ("can_bo", "cán bộ", "xam")):
            if dem[muc]:
                self.hang_dem.addWidget(Chip(f"{dem[muc]} {chu}", tong))
        self.hang_dem.addStretch(1)

    # ---------- thao tác ----------
    def them(self) -> None:
        hop = HopThoaiQuanNhan(self, self.kho, don_vi_id=self.o_don_vi.currentData())
        if hop.exec():
            hieu_ung.thong_bao(self, "thanh_cong", "Đã thêm quân nhân", hop.ho_ten_da_luu)
            self._sau_thay_doi()

    def sua(self, quan_nhan_id: int) -> None:
        hop = HopThoaiQuanNhan(self, self.kho, quan_nhan_id)
        if hop.exec():
            hieu_ung.thong_bao(self, "thanh_cong", "Đã lưu hồ sơ", hop.ho_ten_da_luu)
            self._sau_thay_doi()

    def xoa(self, qn: dict) -> None:
        if not hoi_xac_nhan(self, f"Xoá hồ sơ {qn['ho_ten']}?",
                            f"Hồ sơ và {qn['so_nguoi_than']} số người thân sẽ bị xoá khỏi sổ. Không hoàn tác được.",
                            "Xoá hồ sơ", nguy_hiem=True):
            return
        try:
            self.kho.xoa_quan_nhan(qn["id"])
        except ValueError as loi:
            hieu_ung.thong_bao(self, "canh_bao", "Không xoá được", str(loi))
            return
        am_thanh.phat("xoa")
        hieu_ung.thong_bao(self, "thanh_cong", f"Đã xoá {qn['ho_ten']}", am=False)
        self._sau_thay_doi()

    def tai_bieu_mau(self) -> None:
        duong_dan, _ = QFileDialog.getSaveFileName(self, "Lưu biểu mẫu nhập danh sách",
                                                   str(Path.home() / "bieu-mau-nhap-quan-nhan.xlsx"),
                                                   "Excel (*.xlsx)")
        if not duong_dan:
            return
        try:
            tao_bieu_mau(duong_dan, [d["ky_hieu_day_du"] for d in self.kho.cay_don_vi()[1:]])
        except OSError as loi:
            bao_loi(self, "Không lưu được biểu mẫu", f"{loi.strerror or loi}. File có đang mở trong Excel không?")
            return
        hieu_ung.thong_bao(self, "thanh_cong", "Đã lưu biểu mẫu", Path(duong_dan).name)

    def nhap_excel(self) -> None:
        duong_dan, _ = QFileDialog.getOpenFileName(self, "Chọn file danh sách quân nhân", str(Path.home()),
                                                   "Bảng tính (*.xlsx *.xlsm *.xls)")
        if duong_dan:
            self.nhap_tu_tep(Path(duong_dan))

    def nhap_tu_tep(self, duong_dan: Path) -> None:
        try:
            hop = HopThoaiNhapExcel(self, self.kho, duong_dan, self.o_don_vi.currentData())
        except ValueError as loi:
            bao_loi(self, "Không đọc được file", str(loi))
            return
        if hop.exec() and hop.so_da_nhap:
            phu = f"Bỏ qua {hop.so_bo_qua} dòng trùng hoặc lỗi." if hop.so_bo_qua else "Toàn bộ danh sách hợp lệ."
            hieu_ung.thong_bao(self, "thanh_cong", f"Đã nhập {hop.so_da_nhap} quân nhân", phu)
            self._sau_thay_doi()

    def _sau_thay_doi(self) -> None:
        self.lam_moi()
        self.da_thay_doi.emit()


