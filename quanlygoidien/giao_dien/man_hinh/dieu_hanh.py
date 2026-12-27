"""Màn điều hành một buổi gọi đang diễn ra: tiến độ (trên), các máy (trái), ai chưa gọi / đang gọi / đã gọi (phải)."""

from __future__ import annotations

from datetime import date, datetime

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import am_thanh, bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong, phong_nhan, phong_tieu_de
from quanlygoidien.giao_dien.danh_sach_nguoi import DanhSachNguoi, Dong
from quanlygoidien.giao_dien.hop_thoai import bao_loi, hoi_xac_nhan
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh, do_combo_don_vi
from quanlygoidien.giao_dien.man_hinh.hop_thoai_chon_goi import HopThoaiChonGoi
from quanlygoidien.giao_dien.man_hinh.hop_thoai_goi import HopThoaiCuocDaGhi, HopThoaiDangGoi
from quanlygoidien.giao_dien.man_hinh.may_goi import MUC, TheMay, TheThemMay, ten_nguoi_nghe
from quanlygoidien.giao_dien.man_hinh.nhom_goi import dong_cho
from quanlygoidien.giao_dien.thanh_phan import The, TrangThaiTrong, nut
from quanlygoidien.nghiep_vu.buoi_goi import NHOM_CHO, SO_MAY_TOI_DA, dong_ho, khung_gio, nguoi_tiep_theo
from quanlygoidien.nghiep_vu.danh_muc import KET_QUA_CUOC_GOI
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_thoi_luong
from quanlygoidien.nghiep_vu.van_ban import khoa_so_khop

SO_LAN_BAO = 3          # hết giờ: báo 3 lần, cách nhau
GIAY_GIUA_HAI_LAN = 15

THE_LOC = [("cho", "Chưa gọi"), ("dang", "Đang gọi"), ("da", "Đã gọi")]
TONG_MUC = {"chay": "cam", "sap_het": "ho_phach", "het_gio": "do"}


class _TienDo(QWidget):
    """Nhãn, số lớn, chữ phụ trên một dòng; thanh tiến độ ở dưới."""

    def __init__(self, nhan: str, mau: str, mau_thanh: str):
        super().__init__()
        cot = QVBoxLayout(self)
        cot.setContentsMargins(0, 0, 0, 0)
        cot.setSpacing(6)
        hang = QHBoxLayout()
        hang.setSpacing(10)
        self.so, self.phu, n = QLabel(), QLabel(), QLabel(nhan)
        n.setFont(phong_nhan(13.5))
        self.so.setFont(phong_tieu_de(24))
        self.so.setStyleSheet(f"color: {mau};")
        self.phu.setFont(phong(13))
        for x in (n, self.phu):
            x.setStyleSheet(f"color: {M.CHU_PHU};")
        for x in (n, self.so):
            hang.addWidget(x)
        hang.addStretch(1)
        hang.addWidget(self.phu)
        cot.addLayout(hang)
        self.thanh = QProgressBar()
        self.thanh.setTextVisible(False)
        self.thanh.setFixedHeight(6)
        self.thanh.setRange(0, 1000)
        self.thanh.setStyleSheet(f"QProgressBar {{ background: {M.NEN_PHU}; border: none; border-radius: 3px; }}"
                                 f"QProgressBar::chunk {{ background: {mau_thanh}; border-radius: 3px; }}")
        cot.addWidget(self.thanh)

    def dat(self, so: str, phu: str, ti_le: float) -> None:
        self.so.setText(so)
        self.phu.setText(phu)
        self.thanh.setValue(int(1000 * min(1.0, max(0.0, ti_le))))


class ManHinhDieuHanh(ManHinh):
    TIEU_DE = "Buổi gọi"
    MO_TA = " "
    quay_lai = Signal()
    sua_buoi = Signal(int)
    da_ket_thuc = Signal(int)

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self.buoi: dict | None = None
        self.may: list[TheMay] = []
        self._ds: list[dict] = []
        self._so: list[dict] = []
        self._da_bao: dict[int, int] = {}     # cuộc → số lần đã báo hết giờ
        self._bao_sap_het: set[int] = set()
        self._con_buoi: float | None = None
        self.than.setContentsMargins(32, 24, 32, 24)
        self.than.setSpacing(16)

        self.nut_ve = self.tieu_de.them_nut(nut("Danh sách buổi", "nhe", "arrow-left"))
        self.nut_ve.clicked.connect(self.quay_lai)
        self.nut_sua = self.tieu_de.them_nut(nut("Sửa tên, giờ", "", "pencil"))
        self.nut_sua.clicked.connect(lambda: self.sua_buoi.emit(self.buoi["id"]))
        self.nut_dong = self.tieu_de.them_nut(nut("Kết thúc buổi", "phu", "check"))
        self.nut_dong.clicked.connect(self._ket_thuc_buoi)

        the = The(le=16)
        tien_do = QHBoxLayout()
        tien_do.setSpacing(40)
        self.s_da = _TienDo("Đã gọi", M.XANH_DAM, M.XANH)
        self.s_con = _TienDo("Buổi còn", M.CAM_DAM, M.CAM)
        tien_do.addWidget(self.s_da, 1)
        tien_do.addWidget(self.s_con, 1)
        the.noi_dung.addLayout(tien_do)
        self.than.addWidget(the)

        hang = QHBoxLayout()
        hang.setSpacing(16)
        trai = QWidget()
        cot = QVBoxLayout(trai)
        cot.setContentsMargins(0, 0, 0, 0)
        self.luoi = QGridLayout()
        self.luoi.setSpacing(12)
        self.luoi.setColumnStretch(0, 1)
        self.luoi.setColumnStretch(1, 1)
        cot.addLayout(self.luoi)
        cot.addStretch(1)
        self.o_them = TheThemMay()
        self.o_them.bam.connect(self.them_may)
        hang.addWidget(trai, 1)
        hang.addWidget(self._khung_theo_doi(), 1)
        self.than.addLayout(hang, 1)

        self._nhip = QTimer(self, interval=250)
        self._nhip.timeout.connect(self._tich)

    def _khung_theo_doi(self) -> QWidget:
        the = The(le=14)
        the.noi_dung.setSpacing(10)
        hang = QHBoxLayout()
        hang.setSpacing(2)
        self.nhom_loc = QButtonGroup(self)
        self.nut_loc: dict[str, QPushButton] = {}
        for ma, chu in THE_LOC:
            b = nut(chu, "the_loc")
            b.setFont(phong(13))
            b.setCheckable(True)
            b.clicked.connect(lambda _=False: self._ve_danh_sach())
            self.nhom_loc.addButton(b)
            self.nut_loc[ma] = b
            hang.addWidget(b)
        hang.addStretch(1)
        self.nut_loc["cho"].setChecked(True)
        the.noi_dung.addLayout(hang)
        loc = QHBoxLayout()
        loc.setSpacing(8)
        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Tìm họ tên")
        self.o_tim.setClearButtonEnabled(True)
        self.o_tim.addAction(bieu_tuong.icon("search", M.CHU_MO, 16), QLineEdit.ActionPosition.LeadingPosition)
        self.o_tim.textChanged.connect(self._ve_danh_sach)
        loc.addWidget(self.o_tim, 3)
        self.o_don_vi = QComboBox()
        self.o_don_vi.currentIndexChanged.connect(self._ve_danh_sach)
        loc.addWidget(self.o_don_vi, 2)
        the.noi_dung.addLayout(loc)
        self.ngan = QStackedWidget()
        self.ngan.setMinimumHeight(430)
        self.ds_cho = DanhSachNguoi([104], "phone-outgoing")
        self.ds_cho.itemClicked.connect(lambda _o: self._goi_tu_danh_sach())
        self.ds_dang = DanhSachNguoi([96], "chevron-right")
        self.ds_dang.itemClicked.connect(lambda _o: self._mo_tu_danh_sach())
        self.ds_da = DanhSachNguoi([70], "pencil")
        self.ds_da.itemClicked.connect(lambda _o: self._xem_cuoc())
        self.trong = TrangThaiTrong("circle-check", "Không có ai trong mục này", "")
        for w in (self.ds_cho, self.ds_dang, self.ds_da, self.trong):
            self.ngan.addWidget(w)
        the.noi_dung.addWidget(self.ngan, 1)
        return the

    # ---------- nạp ----------
    def nap(self, buoi_id: int) -> None:
        if not self.buoi or self.buoi["id"] != buoi_id:
            self._con_buoi = None
            self._xoa_may()
            self.nut_loc["cho"].setChecked(True)
            self.o_tim.clear()
        self.buoi = self.kho.lay_buoi_goi(buoi_id)
        self.lam_moi()

    @property
    def dang_dien_ra(self) -> bool:
        return bool(self.buoi) and self.buoi["trang_thai"] == "dang_dien_ra"

    def lam_moi(self) -> None:
        if not self.buoi:
            return
        self.buoi = b = self.kho.lay_buoi_goi(self.buoi["id"])
        if not self.dang_dien_ra:
            self._nhip.stop()
            return
        self.tieu_de.tieu_de.setText(b["ten"])
        dau, cuoi = khung_gio(b)
        self.tieu_de.mo_ta.setText(f"{dau:%H:%M} – {cuoi:%H:%M}  ·  mỗi cuộc {b['thoi_luong_cho_phep'] // 60} phút")
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", self.o_don_vi.currentData(), chien_si=True)
        self._ds = self.kho.theo_doi_buoi(b["id"])
        self._so = [c for c in self.kho.cuoc_goi_cua_buoi(b["id"]) if c["ket_qua"] == "da_goi"]
        self._bay_may()
        self._ve_danh_sach()
        self._tich()
        self._nhip.start()

    # ---------- máy ----------
    def _xoa_may(self) -> None:
        for m in self.may:
            self.luoi.removeWidget(m)
            m.hide()
            m.deleteLater()
        self.may = []

    def _bay_may(self) -> None:
        so_may = self.buoi["so_may"]
        while len(self.may) > so_may:
            m = self.may.pop()
            self.luoi.removeWidget(m)
            m.hide()
            m.deleteLater()
        while len(self.may) < so_may:
            m = TheMay(len(self.may) + 1)
            m.bam.connect(self.mo_may)
            m.ket_thuc.connect(self._ket_thuc_nhanh)
            m.bo.connect(self._bo_may)
            self.luoi.addWidget(m, (m.so - 1) // 2, (m.so - 1) % 2)
            self.may.append(m)
        self.luoi.removeWidget(self.o_them)
        con_cho = so_may < SO_MAY_TOI_DA
        self.o_them.setVisible(con_cho)
        if con_cho:
            self.o_them.chu.setText(f"Thêm Máy {so_may + 1}")
            self.luoi.addWidget(self.o_them, so_may // 2, so_may % 2)
        dang = self.kho.cuoc_dang_goi(self.buoi["id"])
        ranh = [m for m in self.may if m.so not in dang]
        goi_y = dict(zip([m.so for m in ranh], nguoi_tiep_theo(self._ds, len(ranh))))     # mỗi máy rảnh một người khác nhau
        for m in self.may:
            m.dat(dang.get(m.so), m.so == so_may, goi_y.get(m.so))

    def them_may(self) -> None:
        self.kho.dat_so_may(self.buoi["id"], self.buoi["so_may"] + 1)
        am_thanh.phat("mo")
        self.lam_moi()
        hieu_ung.hien_dan(self.may[-1], 240)

    def _bo_may(self, so: int) -> None:
        self.kho.dat_so_may(self.buoi["id"], so - 1)
        self.lam_moi()

    def mo_may(self, so: int, quan_nhan_id: int | None = None) -> None:
        if not self.dang_dien_ra:
            return
        may = self.may[so - 1]
        cuoc = may.cuoc
        if cuoc is None:
            if quan_nhan_id is None and may.goi_y:
                quan_nhan_id = may.goi_y["id"]
            if HopThoaiChonGoi(self.window(), self.kho, self.buoi, so, quan_nhan_id).exec():
                self.lam_moi()
                am_thanh.phat("thanh_cong")
            else:
                self.lam_moi()   # có thể vừa thêm người thân
            return
        hop = HopThoaiDangGoi(self.window(), self.kho, cuoc)
        hop.da_them_gio.connect(self._bay_may)
        hop.exec()
        if hop.viec == "bo":
            self.kho.xoa_cuoc_goi(cuoc["id"])
            am_thanh.phat("xoa")
            self.lam_moi()
        elif hop.viec:
            self._dong_cuoc(so, hop.viec)

    def _ket_thuc_nhanh(self, so: int) -> None:
        self._dong_cuoc(so, "da_goi")

    def _dong_cuoc(self, so: int, ket_qua: str) -> None:
        cuoc = self.may[so - 1].cuoc
        try:
            giay = self.kho.ket_thuc_goi(cuoc["id"], ket_qua)
        except ValueError as loi:
            bao_loi(self.window(), "Chưa ghi được cuộc gọi", str(loi))
            return
        chu = dinh_dang_thoi_luong(giay) if ket_qua == "da_goi" else KET_QUA_CUOC_GOI[ket_qua].lower()
        self.lam_moi()
        hieu_ung.thong_bao(self, "thanh_cong", f"Đã ghi cuộc gọi Máy {so}",
                           f"{cuoc['ho_ten']} · {ten_nguoi_nghe(cuoc)} · {chu}")

    # ---------- nhịp đồng hồ ----------
    def _tich(self) -> None:
        if not self.dang_dien_ra:
            return
        luc = datetime.now()
        dang = 0
        for m in self.may:
            d = m.chay(luc)
            if not d:
                continue
            dang += 1
            ma = m.cuoc["id"]
            if d.muc != "het_gio":
                self._da_bao.pop(ma, None)      # vừa được thêm giờ: báo lại từ đầu
                if d.muc == "sap_het" and ma not in self._bao_sap_het:
                    self._bao_sap_het.add(ma)
                    am_thanh.phat("sap_het")
                elif d.muc == "chay":
                    self._bao_sap_het.discard(ma)
                continue
            qua, lan = d.troi - m.cuoc["thoi_luong_cho_phep"], self._da_bao.get(ma, 0)
            if lan < SO_LAN_BAO and qua >= lan * GIAY_GIUA_HAI_LAN:
                self._da_bao[ma] = lan + 1
                am_thanh.bao_het_gio(m.so)
                if lan == 0:
                    hieu_ung.thong_bao(self, "canh_bao", f"Máy {m.so} hết giờ",
                                       f"{m.cuoc['ho_ten']} đã gọi đủ {m.cuoc['thoi_luong_cho_phep'] // 60} phút.",
                                       am=False)
        if self.nut_loc["dang"].isChecked() and self.ds_dang.count():
            self.ds_dang.cap_nhat(self._dong_dang(luc))
        dau, cuoi = khung_gio(self.buoi)
        con = (cuoi - luc).total_seconds()
        self.s_con.dat(dinh_dang_thoi_luong(con) if con > 0 else f"quá {dinh_dang_thoi_luong(-con)}",
                       f"đến {cuoi:%H:%M}", 1 - con / (cuoi - dau).total_seconds())
        if self._con_buoi is not None and self._con_buoi > 0 >= con:
            hieu_ung.thong_bao(self, "canh_bao", "Hết thời gian buổi gọi",
                               f"Buổi \"{self.buoi['ten']}\" đã đến giờ kết thúc quy định.")
        self._con_buoi = con

    # ---------- danh sách theo dõi ----------
    def _loc(self, ds: list[dict]) -> list[dict]:
        tim = khoa_so_khop(self.o_tim.text())
        dv = self.o_don_vi.currentData()
        nhanh = set(self.kho.id_nhanh(dv)) if dv else None
        return [q for q in ds if tim in khoa_so_khop(q["ho_ten"]) and (nhanh is None or q["don_vi_id"] in nhanh)]

    def _ve_danh_sach(self) -> None:
        if not self.dang_dien_ra:
            return
        da_goi = {q["id"] for q in self._ds if q["buoi_nay"][0]}
        self.s_da.dat(f"{len(da_goi)}/{len(self._ds)}", f"còn {sum(q['nhom'] in NHOM_CHO for q in self._ds)} đồng chí chờ gọi",
                      len(da_goi) / len(self._ds) if self._ds else 0)
        ds, so = self._loc(self._ds), self._loc(self._so)
        cho = [q for q in ds if q["nhom"] in NHOM_CHO]
        dang = self._dong_dang(datetime.now())
        for ma, n in (("cho", len(cho)), ("dang", len(dang)), ("da", len({c["quan_nhan_id"] for c in so}))):
            self.nut_loc[ma].setText(f"{dict(THE_LOC)[ma]}  {n}")
        ma = next(m for m, b in self.nut_loc.items() if b.isChecked())
        if ma == "cho":
            khung, dong = self.ds_cho, dong_cho(cho, date.fromisoformat(self.buoi["ngay"]))
        elif ma == "dang":
            khung, dong = self.ds_dang, dang
        else:
            don_vi = {q["id"]: q["ky_hieu_don_vi"] for q in self._ds}
            khung = self.ds_da
            dong = [Dong(c["id"], c["ho_ten"], " · ".join(x for x in (
                        don_vi.get(c["quan_nhan_id"]), c["bat_dau_luc"][11:16], ten_nguoi_nghe(c), c["ghi_chu"]) if x),
                         cot=[(dinh_dang_thoi_luong(c["thoi_luong"]), "", "xanh")], tong_chinh="xanh",
                         goi_y="Bấm để ghi chú hoặc xoá cuộc ghi nhầm") for c in so]
        khung.dat(dong)
        self.ngan.setCurrentWidget(khung if dong else self.trong)

    def _dong_dang(self, luc: datetime) -> list[Dong]:
        """Người đang gọi, theo thứ tự máy; tên và đồng hồ đổi màu khi sắp hết giờ, hết giờ."""
        don_vi = {q["id"]: q["ky_hieu_don_vi"] for q in self._ds}
        dong = []
        for c in self._loc([m.cuoc for m in self.may if m.cuoc]):
            d = dong_ho(c, luc)
            dong.append(Dong(c["may"], c["ho_ten"],
                             f"Máy {c['may']} · {don_vi.get(c['quan_nhan_id'], '')} · {ten_nguoi_nghe(c)}",
                             cot=[(d.chu, MUC[d.muc][3], TONG_MUC[d.muc])], tong_chinh=TONG_MUC[d.muc]))
        return dong

    def _mo_tu_danh_sach(self) -> None:
        so = self.ds_dang.ma_dang_chon()
        self.ds_dang.setCurrentItem(None)
        if so is not None:
            self.mo_may(so)

    def _goi_tu_danh_sach(self) -> None:
        ma = self.ds_cho.ma_dang_chon()
        self.ds_cho.setCurrentItem(None)
        if ma is None:
            return
        ranh = next((m.so for m in self.may if m.cuoc is None), None)
        if ranh is None:
            hieu_ung.thong_bao(self, "thong_tin", "Chưa có máy rảnh",
                               "Bấm Thêm máy hoặc chờ một cuộc gọi kết thúc.")
            return
        self.mo_may(ranh, ma)

    def _xem_cuoc(self) -> None:
        ma = self.ds_da.ma_dang_chon()
        self.ds_da.setCurrentItem(None)
        cuoc = next((c for c in self._so if c["id"] == ma), None)
        if cuoc and HopThoaiCuocDaGhi(self.window(), self.kho, cuoc).exec():
            self.lam_moi()

    # ---------- kết thúc buổi ----------
    def _ket_thuc_buoi(self) -> None:
        """Còn máy đang gọi: ghi thời gian đến lúc này. Buổi chưa có cuộc nào: bỏ luôn, không để buổi trống trong sổ."""
        ma = self.buoi["id"]
        dang = len(self.kho.cuoc_dang_goi(ma))
        trong = not dang and not self.kho.cuoc_goi_cua_buoi(ma)
        if trong:
            dong_y = hoi_xac_nhan(self.window(), "Bỏ buổi gọi này?", "Buổi chưa có cuộc gọi nào nên sẽ không lưu vào sổ.",
                                  "Bỏ buổi gọi", nguy_hiem=True)
        else:
            chua = sum(1 for q in self._ds if q["nhom"] in NHOM_CHO)
            chu = f"{sum(1 for q in self._ds if q['buoi_nay'][0])} đồng chí đã gọi, {chua} đồng chí chưa được gọi."
            if dang:
                chu += f" {dang} máy đang gọi sẽ được ghi thời gian đến lúc này."
            dong_y = hoi_xac_nhan(self.window(), "Kết thúc buổi gọi?", chu, "Kết thúc buổi")
        if not dong_y:
            return
        try:
            self.kho.huy_buoi(ma) if trong else self.kho.luu_va_dong_buoi(ma)
        except ValueError as loi:
            bao_loi(self.window(), "Chưa kết thúc được buổi", str(loi))
            return
        self.lam_moi()
        if trong:
            self.quay_lai.emit()
            hieu_ung.thong_bao(self.window(), "thong_tin", "Đã bỏ buổi gọi trống")
            return
        self.da_ket_thuc.emit(ma)
        hieu_ung.thong_bao(self.window(), "thanh_cong", "Đã kết thúc buổi gọi", "Có thể mở lại nếu cần ghi thêm.")
