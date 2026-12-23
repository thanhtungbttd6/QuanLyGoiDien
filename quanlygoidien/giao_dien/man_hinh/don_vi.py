"""Phân hệ Đơn vị: cây đại đội → trung đội / tiểu đội / bộ phận; thêm, đổi tên, sắp xếp, xoá.
Logic như phần mềm thăm thân, bỏ tài khoản trung đội."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import am_thanh, bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import HopThoai, bao_loi, hoi_xac_nhan, nhan_tieu_de_truong
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh
from quanlygoidien.giao_dien.thanh_phan import Chip, NutBieuTuong, The, TheChiSo, nut
from quanlygoidien.nghiep_vu.danh_muc import CAP_DON_VI
from quanlygoidien.nghiep_vu.don_vi import CAP_CON_HOP_LE

BIEU_TUONG_CAP = {"dai_doi": "building-2", "trung_doi": "users", "tieu_doi": "user-round", "bo_phan": "shield"}


class HopThoaiDonVi(HopThoai):
    """Thêm / sửa đơn vị: tên + ký hiệu (gợi ý sẵn số tiếp theo)."""

    def __init__(self, cha, tieu_de: str, ten: str, ky_hieu: str, mo_ta: str):
        super().__init__(cha, tieu_de, "network", "xanh", rong=440)
        if mo_ta:
            n = QLabel(mo_ta)
            n.setWordWrap(True)
            n.setFont(phong(13))
            n.setStyleSheet(f"color: {M.CHU_PHU}; border: none;")
            self.than.addWidget(n)
        luoi = QGridLayout()
        luoi.setHorizontalSpacing(12)
        luoi.setVerticalSpacing(6)
        self.o_ten = QLineEdit(ten)
        self.o_ten.setPlaceholderText("Ví dụ: Trung đội 1")
        self.o_ky_hieu = QLineEdit(ky_hieu)
        self.o_ky_hieu.setPlaceholderText("b1, a2, a.ĐL…")
        self.o_ky_hieu.setMaximumWidth(140)
        luoi.addWidget(nhan_tieu_de_truong("Tên đơn vị"), 0, 0)
        luoi.addWidget(nhan_tieu_de_truong("Ký hiệu"), 0, 1)
        luoi.addWidget(self.o_ten, 1, 0)
        luoi.addWidget(self.o_ky_hieu, 1, 1)
        self.than.addLayout(luoi)
        self.them_nut(nut("Huỷ", "nhe")).clicked.connect(self.reject)
        luu = self.them_nut(nut("Lưu", "chinh", "check"))
        luu.setDefault(True)
        luu.clicked.connect(self.accept)
        self.o_ten.selectAll()
        self.o_ten.setFocus()

    def gia_tri(self) -> tuple[str, str]:
        return self.o_ten.text(), self.o_ky_hieu.text()


class DongDonVi(QFrame):
    """Một dòng trong cây đơn vị: thụt lề theo cấp, biểu tượng, tên, ký hiệu, quân số, thao tác."""

    def __init__(self, man: "ManHinhDonVi", dv: dict, dau: bool, cuoi: bool):
        super().__init__()
        self.setObjectName("dongDonVi")
        self.setStyleSheet(f"QFrame#dongDonVi {{ border-radius: 8px; }}"
                           f" QFrame#dongDonVi:hover {{ background: {M.CAM_NHAT_2}; }}")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Nhấp đúp để xem danh sách quân nhân của đơn vị")
        self.dv, self.man = dv, man
        hang = QHBoxLayout(self)
        hang.setContentsMargins(10 + 30 * dv["muc"], 7, 8, 7)
        hang.setSpacing(12)
        goc = dv["cap"] == "dai_doi"
        chip = QLabel()
        chip.setFixedSize(34, 34)
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nen, mau = (M.CAM_NHAT, M.CAM_DAM) if goc else (M.XANH_NHAT, M.XANH_DAM)
        chip.setPixmap(bieu_tuong.anh(BIEU_TUONG_CAP.get(dv["cap"], "users"), mau, 18))
        chip.setStyleSheet(f"background: {nen}; border-radius: 10px;")
        hang.addWidget(chip)
        cot = QVBoxLayout()
        cot.setSpacing(1)
        ten = QLabel(dv["ten"])
        ten.setFont(phong(16 if goc else 14.5, QFont.Weight.Bold if goc else QFont.Weight.DemiBold))
        cot.addWidget(ten)
        phu = QLabel(CAP_DON_VI[dv["cap"]] + (f" · {dv['so_con']} đơn vị trực thuộc" if dv["so_con"] else ""))
        phu.setFont(phong(12))
        phu.setStyleSheet(f"color: {M.CHU_PHU};")
        cot.addWidget(phu)
        hang.addLayout(cot, 1)
        hang.addWidget(Chip(dv["ky_hieu_day_du"], "cam" if goc else "xanh"))
        qs = QLabel(f"{dv['quan_so_tong']} người")
        qs.setFont(phong(13.5, QFont.Weight.DemiBold))
        qs.setMinimumWidth(80)
        qs.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        hang.addWidget(qs)
        hang.addSpacing(8)

        thao_tac = QHBoxLayout()
        thao_tac.setSpacing(2)
        if dv["cap"] == "trung_doi":
            b = NutBieuTuong("plus", "Thêm tiểu đội vào " + dv["ten"])
            b.clicked.connect(lambda: man.them(dv["id"], "tieu_doi"))
            thao_tac.addWidget(b)
        b = NutBieuTuong("pencil", "Đổi tên, ký hiệu")
        b.clicked.connect(lambda: man.sua(dv))
        thao_tac.addWidget(b)
        if not goc:
            for ten_bt, goi_y, buoc, an in (("arrow-up", "Đưa lên", -1, dau), ("arrow-down", "Đưa xuống", 1, cuoi)):
                b = NutBieuTuong(ten_bt, goi_y)
                b.setEnabled(not an)
                b.clicked.connect(lambda _=False, s=buoc: man.doi_thu_tu(dv["id"], s))
                thao_tac.addWidget(b)
            b = NutBieuTuong("trash-2", "Xoá đơn vị", xoa=True)
            b.clicked.connect(lambda: man.xoa(dv))
            thao_tac.addWidget(b)
        khung = QWidget()
        khung.setLayout(thao_tac)
        khung.setFixedWidth(5 * 34)
        thao_tac.setAlignment(Qt.AlignmentFlag.AlignRight)
        thao_tac.setContentsMargins(0, 0, 0, 0)
        hang.addWidget(khung)

    def mouseDoubleClickEvent(self, _e):  # noqa: N802
        self.man.xem_quan_nhan.emit(self.dv["id"])


class ManHinhDonVi(ManHinh):
    TIEU_DE = "Đơn vị"
    MO_TA = "Tổ chức đại đội: trung đội, tiểu đội, bộ phận. Nhấp đúp một đơn vị để xem quân nhân."

    xem_quan_nhan = Signal(int)
    da_thay_doi = Signal()

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        b = self.tieu_de.them_nut(nut("Thêm bộ phận", "", "shield"))
        b.clicked.connect(lambda: self.them(self.kho.dai_doi()["id"], "bo_phan"))
        b = self.tieu_de.them_nut(nut("Thêm tiểu đội trực thuộc", "phu", "user-round"))
        b.clicked.connect(lambda: self.them(self.kho.dai_doi()["id"], "tieu_doi"))
        b = self.tieu_de.them_nut(nut("Thêm trung đội", "chinh", "plus"))
        b.clicked.connect(lambda: self.them(self.kho.dai_doi()["id"], "trung_doi"))

        hang = QHBoxLayout()
        hang.setSpacing(16)
        self.the_b = TheChiSo("Trung đội", "users", "cam")
        self.the_a = TheChiSo("Tiểu đội", "user-round", "xanh")
        self.the_qs = TheChiSo("Quân số đang công tác", "building-2", "xanh")
        for t in (self.the_b, self.the_a, self.the_qs):
            hang.addWidget(t)
        self.than.addLayout(hang)
        self.the_cay = The("Cơ cấu tổ chức")
        self.danh_sach = QVBoxLayout()
        self.danh_sach.setSpacing(2)
        self.the_cay.noi_dung.addLayout(self.danh_sach)
        self.than.addWidget(self.the_cay)
        self.than.addStretch(1)

    def lam_moi(self) -> None:
        cay = self.kho.cay_don_vi()
        while self.danh_sach.count():
            w = self.danh_sach.takeAt(0).widget()
            if w:
                w.deleteLater()
        dong = []
        for d in cay:
            anh_em = [x for x in cay if x["cha_id"] == d["cha_id"]]
            w = DongDonVi(self, d, anh_em[0] is d, anh_em[-1] is d)
            self.danh_sach.addWidget(w)
            dong.append(w)
        hieu_ung.hien_lan_luot(dong, ms=240, cach=18)
        dem = {c: sum(1 for d in cay if d["cap"] == c) for c in CAP_DON_VI}
        hieu_ung.dem_so(self.the_b.so, dem["trung_doi"])
        self.the_b.phu.setText(f"{dem['bo_phan']} bộ phận")
        hieu_ung.dem_so(self.the_a.so, dem["tieu_doi"])
        self.the_a.phu.setText(f"{sum(1 for d in cay if d['cap'] == 'tieu_doi' and d['muc'] == 1)} tiểu đội trực thuộc")
        hieu_ung.dem_so(self.the_qs.so, cay[0]["quan_so_tong"] if cay else 0)
        self.the_qs.phu.setText(cay[0]["ten"] if cay else "")

    # ---------- thao tác ----------
    def them(self, cha_id: int, cap: str) -> None:
        cha = self.kho.lay_don_vi(cha_id)
        if cap not in CAP_CON_HOP_LE.get(cha["cap"], ()):
            return
        ten, ky_hieu = self.kho.goi_y_don_vi_moi(cap, cha_id)
        tieu = {"trung_doi": "Thêm trung đội", "tieu_doi": "Thêm tiểu đội", "bo_phan": "Thêm bộ phận"}[cap]
        mo_ta = f"Thuộc {cha['ten']}." + (" Ví dụ: Ban chỉ huy (BCH), C bộ, Tổ nuôi quân." if cap == "bo_phan" else "")
        hop = HopThoaiDonVi(self, tieu, ten, ky_hieu, mo_ta)
        while hop.exec():
            try:
                self.kho.them_don_vi(*hop.gia_tri(), cap, cha_id)
            except ValueError as loi:
                bao_loi(self, "Chưa thêm được", str(loi))
                continue
            hieu_ung.thong_bao(self, "thanh_cong", f"Đã thêm {hop.gia_tri()[0]}", f"Thuộc {cha['ten']}.")
            self._sau_thay_doi()
            break

    def sua(self, dv: dict) -> None:
        hop = HopThoaiDonVi(self, "Sửa đơn vị", dv["ten"], dv["ky_hieu"], "")
        while hop.exec():
            try:
                self.kho.sua_don_vi(dv["id"], *hop.gia_tri())
            except ValueError as loi:
                bao_loi(self, "Chưa lưu được", str(loi))
                continue
            hieu_ung.thong_bao(self, "thanh_cong", "Đã lưu thay đổi", hop.gia_tri()[0])
            self._sau_thay_doi()
            break

    def xoa(self, dv: dict) -> None:
        if not hoi_xac_nhan(self, f"Xoá {dv['ten']}?", "Đơn vị bị xoá sẽ không còn trong danh mục. "
                            "Chỉ xoá được khi không còn đơn vị trực thuộc và hồ sơ quân nhân.", "Xoá", nguy_hiem=True):
            return
        try:
            self.kho.xoa_don_vi(dv["id"])
        except ValueError as loi:
            hieu_ung.thong_bao(self, "canh_bao", "Không xoá được", str(loi))
            return
        am_thanh.phat("xoa")
        hieu_ung.thong_bao(self, "thanh_cong", f"Đã xoá {dv['ten']}", am=False)
        self._sau_thay_doi()

    def doi_thu_tu(self, don_vi_id: int, buoc: int) -> None:
        self.kho.doi_thu_tu_don_vi(don_vi_id, buoc)
        self.lam_moi()

    def _sau_thay_doi(self) -> None:
        self.lam_moi()
        self.da_thay_doi.emit()
