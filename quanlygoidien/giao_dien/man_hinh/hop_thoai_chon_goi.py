"""Hộp thoại của một máy rảnh: chọn chiến sĩ, chọn (hoặc thêm) người thân, chọn cách đếm rồi bắt đầu gọi."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QFont, QPainter
from PySide6.QtWidgets import (
    QAbstractButton, QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QSpinBox,
    QStackedWidget, QVBoxLayout, QWidget,
)

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.danh_sach_nguoi import DanhSachNguoi
from quanlygoidien.giao_dien.hop_thoai import HopThoai, bao_loi, nhan_tieu_de_truong
from quanlygoidien.giao_dien.man_hinh.co_so import do_combo_don_vi
from quanlygoidien.giao_dien.man_hinh.hop_thoai_goi import _nhan
from quanlygoidien.giao_dien.man_hinh.nhom_goi import dong_cho, dong_da, dong_dang
from quanlygoidien.giao_dien.thanh_phan import TrangThaiTrong, nut
from quanlygoidien.nghiep_vu import so_dien_thoai
from quanlygoidien.nghiep_vu.buoi_goi import PHUT_MOI_CUOC_TOI_DA, nguoi_tiep_theo
from quanlygoidien.nghiep_vu.danh_muc import KY_HIEU_CAP_BAC, QUAN_HE
from quanlygoidien.nghiep_vu.thoi_gian import cach_day, so_ngay_tu
from quanlygoidien.nghiep_vu.van_ban import khoa_so_khop


class NutChon(QAbstractButton):
    """Ô chọn lớn có biểu tượng, hai dòng chữ và chữ phụ bên phải; đang chọn thì nền cam nhạt."""

    def __init__(self, ten_bt: str, chinh: str, phu: str = "", phai: str = "", cao: int = 54):
        super().__init__()
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(cao)
        self.setMinimumWidth(120)
        self.chinh, self.phu, self.phai = chinh, phu, phai
        self.setAccessibleName(chinh)
        self._bt = (bieu_tuong.anh(ten_bt, M.CHU_PHU, 18), bieu_tuong.anh(ten_bt, M.CAM_DAM, 18))
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(200, self.height())

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        chon = self.isChecked()
        nhan = chon or self.underMouse() or self.hasFocus()
        p.setPen(M.q(M.CAM if chon or self.hasFocus() else M.CAM_VIEN if nhan else M.VIEN_DAM))
        p.setBrush(M.q(M.CAM_NHAT if chon else M.CAM_NHAT_2 if nhan else M.THE))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 9, 9)
        p.drawPixmap(14, (self.height() - 18) // 2, self._bt[1 if nhan else 0])
        trai = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        p.setPen(M.q(M.CAM_DAM if chon else M.CHU))
        p.setFont(phong(14, QFont.Weight.DemiBold))
        if self.phu:
            p.drawText(QRectF(44, 8, self.width() - 160, 20), trai, self.chinh)
            p.setPen(M.q(M.CHU_PHU))
            p.setFont(phong(12.5))
            p.drawText(QRectF(44, 28, self.width() - 160, 18), trai, self.phu)
        else:
            p.drawText(QRectF(44, 0, self.width() - 48, self.height()), trai, self.chinh)
        if self.phai:
            p.setPen(M.q(M.CHU_PHU))
            p.setFont(phong(12))
            p.drawText(QRectF(self.width() - 130, 0, 116, self.height()),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self.phai)
        p.end()


class HopThoaiChonGoi(HopThoai):
    """Máy rảnh: chọn chiến sĩ → chọn (hoặc thêm) người thân → chọn cách đếm → bắt đầu."""

    def __init__(self, cha, kho: Kho, buoi: dict, may: int, quan_nhan_id: int | None = None):
        super().__init__(cha, f"Máy {may} – cuộc gọi mới", "phone-outgoing", "cam", rong=980)
        self.kho, self.buoi, self.may = kho, buoi, may
        self.nguoi_than_id: int | None = None
        self.quan_nhan: dict | None = None
        self._ds = kho.theo_doi_buoi(buoi["id"])      # đã xếp theo nhóm nên gọi trước
        self._ngay = date.fromisoformat(buoi["ngay"])

        hang = QHBoxLayout()
        hang.setSpacing(24)
        self.than.addLayout(hang)
        hang.addLayout(self._cot_chien_si(), 9)
        self.ngan = QStackedWidget()
        self.ngan.setStyleSheet("QStackedWidget { border: none; }")
        self.ngan.addWidget(TrangThaiTrong("user-round", "Chọn chiến sĩ thực hiện cuộc gọi",
                                           "Danh sách bên trái xếp người nên gọi trước lên đầu."))
        self.ngan.addWidget(self._cot_cuoc_goi())
        hang.addWidget(self.ngan, 11)

        self.them_nut(nut("Huỷ", "nhe")).clicked.connect(self.reject)
        self.nut_goi = self.them_nut(nut("Bắt đầu gọi", "chinh", "phone-call"))
        self.nut_goi.setMinimumHeight(44)
        self.nut_goi.setMinimumWidth(180)
        self.nut_goi.setAutoDefault(False)
        self.nut_goi.setEnabled(False)
        self.nut_goi.clicked.connect(self.bat_dau)
        self._loc()
        if quan_nhan_id is None:            # chọn sẵn người nên gọi nhất, đổi người chỉ cần bấm tên khác
            tiep = nguoi_tiep_theo(self._ds, 1)
            quan_nhan_id = tiep[0]["id"] if tiep else None
        if quan_nhan_id is not None:
            self.ds.chon(quan_nhan_id)
        self.o_tim.setFocus()

    # ---------- cột trái ----------
    def _cot_chien_si(self) -> QVBoxLayout:
        cot = QVBoxLayout()
        cot.setSpacing(8)
        cot.addWidget(nhan_tieu_de_truong("Chiến sĩ thực hiện cuộc gọi"))
        loc = QHBoxLayout()
        loc.setSpacing(8)
        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Gõ tên, không cần dấu")
        self.o_tim.setClearButtonEnabled(True)
        self.o_tim.textChanged.connect(self._loc)
        self.o_tim.returnPressed.connect(self._chon_dau)
        loc.addWidget(self.o_tim, 5)
        self.o_don_vi = QComboBox()
        self.o_don_vi.setMinimumWidth(100)
        self.o_don_vi.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", chien_si=True)
        self.o_don_vi.currentIndexChanged.connect(self._loc)
        loc.addWidget(self.o_don_vi, 4)
        cot.addLayout(loc)
        self.ds = DanhSachNguoi([104])
        self.ds.setMinimumHeight(440)
        self.ds.currentItemChanged.connect(lambda *_: self._doi_chien_si())
        cot.addWidget(self.ds, 1)
        return cot

    def _loc(self) -> None:
        tim = khoa_so_khop(self.o_tim.text())
        dv = self.o_don_vi.currentData()
        nhanh = set(self.kho.id_nhanh(dv)) if dv else None
        ds = [q for q in self._ds if tim in khoa_so_khop(q["ho_ten"]) and (nhanh is None or q["don_vi_id"] in nhanh)]
        self.ds.dat(dong_cho(ds, self._ngay) + dong_da(ds) + dong_dang(ds))
        if self.ds.ma_dang_chon() is None:
            self._doi_chien_si()

    def _chon_dau(self) -> None:
        for i in range(self.ds.count()):
            if self.ds.item(i).flags() & Qt.ItemFlag.ItemIsSelectable:
                self.ds.setCurrentRow(i)
                return

    # ---------- cột phải ----------
    def _cot_cuoc_goi(self) -> QWidget:
        w = QWidget()
        cot = QVBoxLayout(w)
        cot.setContentsMargins(0, 0, 0, 0)
        cot.setSpacing(8)
        the = QFrame()
        the.setObjectName("theQn")
        the.setStyleSheet(f"QFrame#theQn {{ background: {M.XANH_NHAT}; border: none; border-radius: 10px; }}")
        trong = QVBoxLayout(the)
        trong.setContentsMargins(16, 12, 16, 12)
        trong.setSpacing(3)
        self.n_ten = QLabel()
        self.n_ten.setFont(phong_tieu_de(20))
        trong.addWidget(self.n_ten)
        self.n_goi = _nhan(co=12.5, mau=M.XANH_DAM, dam=QFont.Weight.Medium)
        self.n_goi.setWordWrap(True)
        self.n_goi.setMinimumHeight(36)
        trong.addWidget(self.n_goi)
        cot.addWidget(the)

        dau = QHBoxLayout()
        dau.addWidget(nhan_tieu_de_truong("Gọi cho"), 1)
        self.nut_them = nut("Người thân mới", "phu", "user-plus")
        self.nut_them.setAutoDefault(False)
        self.nut_them.clicked.connect(lambda: self._mo_them(True))
        dau.addWidget(self.nut_them)
        cot.addSpacing(4)
        cot.addLayout(dau)

        self.o_them = QWidget()
        them = QHBoxLayout(self.o_them)
        them.setContentsMargins(0, 0, 0, 0)
        them.setSpacing(6)
        self.o_quan_he = QComboBox()
        for ma, chu in QUAN_HE.items():
            self.o_quan_he.addItem(chu, ma)
        self.o_quan_he.setCurrentIndex(self.o_quan_he.findData("me"))
        them.addWidget(self.o_quan_he, 3)
        self.o_ten = QLineEdit()
        self.o_ten.setPlaceholderText("Họ tên")
        them.addWidget(self.o_ten, 4)
        self.o_so = QLineEdit()
        self.o_so.setPlaceholderText("Số điện thoại")
        self.o_so.returnPressed.connect(self._luu_nguoi_than)
        them.addWidget(self.o_so, 4)
        luu = nut("Lưu", "phu", "check")
        luu.setAutoDefault(False)
        luu.clicked.connect(self._luu_nguoi_than)
        them.addWidget(luu)
        cot.addWidget(self.o_them)

        cuon = QScrollArea()
        cuon.setWidgetResizable(True)
        cuon.setMinimumHeight(180)
        ruot = QWidget()
        self.o_nt = QVBoxLayout(ruot)
        self.o_nt.setContentsMargins(0, 0, 4, 0)
        self.o_nt.setSpacing(6)
        cuon.setWidget(ruot)
        cot.addWidget(cuon, 1)

        cot.addWidget(nhan_tieu_de_truong("Đồng hồ"))
        self.nhom_dem = QButtonGroup(self)
        che_do = QHBoxLayout()
        che_do.setSpacing(8)
        self.b_nguoc = NutChon("hourglass", "Đếm ngược", cao=44)
        self.b_xuoi = NutChon("timer", "Bấm giờ", cao=44)
        for b in (self.b_nguoc, self.b_xuoi):
            self.nhom_dem.addButton(b)
            che_do.addWidget(b, 1)
        self.o_phut = QSpinBox()
        self.o_phut.setRange(1, PHUT_MOI_CUOC_TOI_DA)
        self.o_phut.setValue(max(1, self.buoi["thoi_luong_cho_phep"] // 60))
        self.o_phut.setSuffix(" phút")
        self.o_phut.setFixedWidth(90)
        self.o_phut.setFont(phong(14, QFont.Weight.DemiBold))
        self.b_bot, self.b_cong = nut("−"), nut("+")
        for b, buoc in ((self.b_bot, -1), (self.b_cong, 1)):
            b.setFixedSize(38, 38)
            b.setStyleSheet("padding: 0; font-size: 18px;")
            b.setAutoDefault(False)
            b.setAutoRepeat(True)
            b.clicked.connect(lambda _=False, x=buoc: self.o_phut.stepBy(x))
        for x in (self.b_bot, self.o_phut, self.b_cong):
            che_do.addWidget(x)
        self.b_nguoc.toggled.connect(lambda bat: [x.setEnabled(bat) for x in (self.b_bot, self.o_phut, self.b_cong)])
        (self.b_nguoc if self.kho.lay_thong_tin("che_do_dem", "dem_nguoc") == "dem_nguoc" else self.b_xuoi).click()
        cot.addLayout(che_do)
        return w

    def _doi_chien_si(self) -> None:
        ma = self.ds.ma_dang_chon()
        self.quan_nhan = next((q for q in self._ds if q["id"] == ma), None)
        self.ngan.setCurrentIndex(1 if self.quan_nhan else 0)
        self.nguoi_than_id = None
        q = self.quan_nhan
        if q:
            self.n_ten.setText(q["ho_ten"])
            cb = KY_HIEU_CAP_BAC.get(q["cap_bac"], q["cap_bac"])
            gan = cach_day(so_ngay_tu(q["lan_goi_cuoi"], self._ngay))
            self.n_goi.setText(
                " · ".join(x for x in (cb, q["chuc_vu"], q["ky_hieu_don_vi"]) if x) + "\n"
                + (f"Đã gọi {q['buoi_nay'][0]} cuộc trong buổi này" if q["buoi_nay"][0] else
                   gan if q["lan_goi_cuoi"] is None else f"Gọi gần nhất: {gan.lower()}")
                + f"  ·  tuần này {q['tuan'][0]} cuộc")
            self._do_nguoi_than()
        self._cap_nhat_nut()

    def _do_nguoi_than(self, chon: int | None = None) -> None:
        while self.o_nt.count():
            w = self.o_nt.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        self.nguoi_than_id = None
        self.nhom_nt = QButtonGroup(self)
        ds = self.kho.danh_ba(self.quan_nhan["id"])
        lan = self.kho.so_lan_goi_theo_so(self.quan_nhan["id"])
        for i, nt in enumerate(ds):
            so = lan.get(nt["so_dien_thoai"], 0)
            b = NutChon("phone", f"{QUAN_HE.get(nt['quan_he'], '')}" + (f" · {nt['ho_ten']}" if nt["ho_ten"] else ""),
                        so_dien_thoai.dinh_dang(nt["so_dien_thoai"]), f"đã gọi {so} lần" if so else "chưa gọi")
            self.nhom_nt.addButton(b)
            b.toggled.connect(lambda bat, ma=nt["id"]: bat and self._chon_nguoi_than(ma))
            self.o_nt.addWidget(b)
            if nt["id"] == chon or (chon is None and i == 0):
                b.setChecked(True)
        if not ds:
            self.o_nt.addWidget(_nhan("Chiến sĩ chưa có số người thân. Nhập số ở ô phía trên rồi bấm Lưu.", 13,
                                      M.CHU_PHU))
        self.o_nt.addStretch(1)
        self._mo_them(not ds, lay_con_tro=False)

    def _mo_them(self, mo: bool, lay_con_tro: bool = True) -> None:
        self.o_them.setVisible(mo)
        self.nut_them.setVisible(not mo)
        if mo and lay_con_tro:
            self.o_ten.setFocus()

    def _chon_nguoi_than(self, ma: int) -> None:
        self.nguoi_than_id = ma
        self._cap_nhat_nut()

    def _luu_nguoi_than(self) -> None:
        try:
            ma = self.kho.them_nguoi_than(self.quan_nhan["id"], {
                "quan_he": self.o_quan_he.currentData(), "ho_ten": self.o_ten.text(), "so_dien_thoai": self.o_so.text()})
        except ValueError as loi:
            bao_loi(self, "Chưa lưu được người thân", str(loi))
            return
        self.o_ten.clear()
        self.o_so.clear()
        self._do_nguoi_than(ma)
        hieu_ung.thong_bao(self.parentWidget(), "thanh_cong", "Đã thêm người thân",
                           f"Lưu vào danh bạ của {self.quan_nhan['ho_ten']}.")

    def _cap_nhat_nut(self) -> None:
        if hasattr(self, "nut_goi"):
            self.nut_goi.setEnabled(bool(self.quan_nhan and self.nguoi_than_id))

    def bat_dau(self) -> None:
        che_do = "dem_nguoc" if self.b_nguoc.isChecked() else "bam_gio"
        try:
            self.kho.bat_dau_goi(self.buoi["id"], self.may, self.quan_nhan["id"], self.nguoi_than_id, che_do,
                                 self.o_phut.value() * 60)
        except ValueError as loi:
            bao_loi(self, "Chưa bắt đầu được", str(loi))
            return
        self.kho.dat_thong_tin("che_do_dem", che_do)
        self.accept()
