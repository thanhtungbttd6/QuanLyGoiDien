"""Màn điều hành một buổi gọi: các máy (trái), theo dõi ai đã / chưa được gọi (phải), số liệu nhanh (trên)."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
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
from quanlygoidien.giao_dien.man_hinh.hop_thoai_goi import HopThoaiChonGoi, HopThoaiCuocDaGhi, HopThoaiDangGoi
from quanlygoidien.giao_dien.man_hinh.may_goi import TheMay, TheThemMay, ten_nguoi_nghe
from quanlygoidien.giao_dien.thanh_phan import The, TrangThaiTrong, nut
from quanlygoidien.nghiep_vu.buoi_goi import SO_MAY_TOI_DA, khung_gio
from quanlygoidien.nghiep_vu.danh_muc import KET_QUA_CUOC_GOI
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_ngay, dinh_dang_thoi_luong
from quanlygoidien.nghiep_vu.van_ban import khoa_so_khop

SO_LAN_BAO = 3          # hết giờ: báo 3 lần, cách nhau
GIAY_GIUA_HAI_LAN = 15

THE_LOC = [("chua", "Chưa gọi"), ("da", "Đã gọi"), ("nhieu", "Gọi nhiều trong tuần"), ("so", "Sổ buổi này")]


class _SoNhanh(The):
    """Thẻ số liệu thấp: nhãn, số, dòng so sánh."""

    def __init__(self, nhan: str, mau: str):
        super().__init__(le=14)
        self.noi_dung.setSpacing(1)
        n = QLabel(nhan)
        n.setFont(phong_nhan(12.5))
        n.setStyleSheet(f"color: {M.CHU_PHU};")
        self.noi_dung.addWidget(n)
        self.so = QLabel()
        self.so.setFont(phong_tieu_de(27))
        self.so.setStyleSheet(f"color: {mau};")
        self.noi_dung.addWidget(self.so)
        self.phu = QLabel()
        self.phu.setFont(phong(12))
        self.phu.setStyleSheet(f"color: {M.CHU_PHU};")
        self.noi_dung.addWidget(self.phu)

    def dat(self, so: str, phu: str) -> None:
        self.so.setText(so)
        self.phu.setText(phu)


class ManHinhDieuHanh(ManHinh):
    TIEU_DE = "Buổi gọi"
    MO_TA = " "
    quay_lai = Signal()
    sua_buoi = Signal(int)
    da_mo_lai = Signal(int)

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
        self.nut_mo_lai = self.tieu_de.them_nut(nut("Mở lại buổi", "phu", "play"))
        self.nut_mo_lai.clicked.connect(self._mo_lai)

        so = QHBoxLayout()
        so.setSpacing(12)
        self.s_da = _SoNhanh("Đã được gọi", M.XANH_DAM)
        self.s_chua = _SoNhanh("Chưa được gọi", M.HO_PHACH)
        self.s_gio = _SoNhanh("Tổng thời gian gọi", M.CHU)
        self.s_con = _SoNhanh("Thời gian còn lại của buổi", M.CAM_DAM)
        self.thanh = QProgressBar()
        self.thanh.setTextVisible(False)
        self.thanh.setFixedHeight(4)
        self.thanh.setRange(0, 1000)
        self.thanh.setStyleSheet(f"QProgressBar {{ background: {M.NEN_PHU}; border: none; border-radius: 2px; }}"
                                 f"QProgressBar::chunk {{ background: {M.CAM}; border-radius: 2px; }}")
        self.s_con.noi_dung.addWidget(self.thanh)
        for s in (self.s_da, self.s_chua, self.s_gio, self.s_con):
            so.addWidget(s, 1)
        self.than.addLayout(so)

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
        self.nut_loc["chua"].setChecked(True)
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
        self.giai_thich = QLabel()
        self.giai_thich.setFont(phong(12))
        self.giai_thich.setStyleSheet(f"color: {M.CHU_PHU};")
        the.noi_dung.addWidget(self.giai_thich)
        self.ngan = QStackedWidget()
        self.ngan.setMinimumHeight(430)
        self.ds_nguoi = DanhSachNguoi([82, 82], "phone-outgoing")
        self.ds_nguoi.itemClicked.connect(lambda _o: self._goi_tu_danh_sach())
        self.ds_da = DanhSachNguoi([78, 78, 82])
        self.ds_so = DanhSachNguoi([146], "pencil")
        self.ds_so.itemClicked.connect(lambda _o: self._xem_cuoc())
        self.trong = TrangThaiTrong("circle-check", "Không có ai trong mục này", "")
        for w in (self.ds_nguoi, self.ds_da, self.ds_so, self.trong):
            self.ngan.addWidget(w)
        the.noi_dung.addWidget(self.ngan, 1)
        return the

    # ---------- nạp ----------
    def nap(self, buoi_id: int) -> None:
        if not self.buoi or self.buoi["id"] != buoi_id:
            self._con_buoi = None
            self._xoa_may()
            self.nut_loc["chua"].setChecked(True)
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
        dien_ra = self.dang_dien_ra
        self.tieu_de.tieu_de.setText(b["ten"])
        dau, cuoi = khung_gio(b)
        self.tieu_de.mo_ta.setText(
            f"{dinh_dang_ngay(dau.date())}  ·  {dau:%H:%M} – {cuoi:%H:%M}  ·  mỗi cuộc {b['thoi_luong_cho_phep'] // 60}"
            f" phút  ·  {'đang diễn ra' if dien_ra else 'đã kết thúc'}")
        for w in (self.nut_sua, self.nut_dong):
            w.setVisible(dien_ra)
        self.nut_mo_lai.setVisible(not dien_ra)
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", self.o_don_vi.currentData(), chien_si=True)
        self._bay_may()
        self._ds = self.kho.theo_doi_buoi(b["id"])
        self._so = self.kho.cuoc_goi_cua_buoi(b["id"])
        self._so_lieu()
        self._ve_danh_sach()
        self._tich()
        self._nhip.start() if dien_ra else self._nhip.stop()

    def _so_lieu(self) -> None:
        truoc = self.kho.buoi_truoc(self.buoi)
        da = sum(1 for q in self._ds if q["buoi_nay"][0])
        chua = [q for q in self._ds if not q["buoi_nay"][0]]
        lien = sum(1 for q in chua if not q["buoi_truoc"][0])
        self.s_da.dat(f"{da} / {len(self._ds)}",
                      f"buổi trước {truoc['so_nguoi']} người" if truoc else "chưa có buổi trước để so")
        self.s_chua.dat(str(len(chua)), f"{lien} người chưa gọi cả buổi trước" if truoc else "người")
        cuoc, giay = self.buoi["so_cuoc"], self.buoi["tong_giay"]
        tb = f"TB {dinh_dang_thoi_luong(giay / cuoc)}/cuộc" if cuoc else "chưa có cuộc nào"
        if truoc:
            tb += f" · buổi trước {dinh_dang_thoi_luong(truoc['tong_giay'] / truoc['so_cuoc'])}"
        self.s_gio.dat(dinh_dang_thoi_luong(giay), tb)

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
        con_cho = self.dang_dien_ra and so_may < SO_MAY_TOI_DA
        self.o_them.setVisible(con_cho)
        if con_cho:
            self.o_them.chu.setText(f"Thêm Máy {so_may + 1}")
            self.luoi.addWidget(self.o_them, so_may // 2, so_may % 2)
        dang = self.kho.cuoc_dang_goi(self.buoi["id"])
        for m in self.may:
            m.setEnabled(self.dang_dien_ra)
            m.dat(dang.get(m.so), bo_duoc=self.dang_dien_ra and m.so == so_may)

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
        cuoc = self.may[so - 1].cuoc
        if cuoc is None:
            if HopThoaiChonGoi(self.window(), self.kho, self.buoi, so, quan_nhan_id).exec():
                self.may[so - 1].vua_xong = ""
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
        may = self.may[so - 1]
        cuoc = may.cuoc
        try:
            giay = self.kho.ket_thuc_goi(cuoc["id"], ket_qua)
        except ValueError as loi:
            bao_loi(self.window(), "Chưa ghi được cuộc gọi", str(loi))
            return
        chu = dinh_dang_thoi_luong(giay) if ket_qua == "da_goi" else KET_QUA_CUOC_GOI[ket_qua].lower()
        may.vua_xong = f"Vừa xong: {cuoc['ho_ten']}, {chu}"
        self.lam_moi()
        hieu_ung.thong_bao(self, "thanh_cong", f"Đã ghi cuộc gọi Máy {so}",
                           f"{cuoc['ho_ten']} · {ten_nguoi_nghe(cuoc)} · {chu}")

    # ---------- nhịp đồng hồ ----------
    def _tich(self) -> None:
        if not self.buoi:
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
        dau, cuoi = khung_gio(self.buoi)
        phu = f"{dau:%H:%M} – {cuoi:%H:%M} · {dang} máy đang gọi"
        if not self.dang_dien_ra:
            self.s_con.dat("Đã kết thúc", f"{dau:%H:%M} – {cuoi:%H:%M} · {len(self.may)} máy")
            self.thanh.setValue(1000)
            return
        con = (cuoi - luc).total_seconds()
        self.s_con.dat(dinh_dang_thoi_luong(con) if con > 0 else f"Quá {dinh_dang_thoi_luong(-con)}", phu)
        toan = (cuoi - dau).total_seconds()
        self.thanh.setValue(int(1000 * min(1.0, max(0.0, 1 - con / toan))))
        if self._con_buoi is not None and self._con_buoi > 0 >= con:
            hieu_ung.thong_bao(self, "canh_bao", "Hết thời gian buổi gọi",
                               f"Buổi \"{self.buoi['ten']}\" đã đến giờ kết thúc quy định.")
        self._con_buoi = con

    # ---------- danh sách theo dõi ----------
    def _ve_danh_sach(self) -> None:
        if not self.buoi:
            return
        tim = khoa_so_khop(self.o_tim.text())
        dv = self.o_don_vi.currentData()
        nhanh = set(self.kho.id_nhanh(dv)) if dv else None

        def lay(ds: list[dict]) -> list[dict]:
            return [q for q in ds if tim in khoa_so_khop(q["ho_ten"]) and (nhanh is None or q["don_vi_id"] in nhanh)]

        ds = lay(self._ds)
        nhom = {"chua": [q for q in ds if not q["buoi_nay"][0]],
                "da": sorted((q for q in ds if q["buoi_nay"][0]), key=lambda q: -q["buoi_nay"][1]),
                "nhieu": sorted((q for q in ds if q["goi_nhieu"]), key=lambda q: (-q["tuan"][0], -q["tuan"][1])),
                "so": lay(self._so)}
        for ma, chu in THE_LOC:
            self.nut_loc[ma].setText(f"{chu} {len(nhom[ma])}")
        ma = next(m for m, b in self.nut_loc.items() if b.isChecked())
        self.giai_thich.setText({
            "chua": "Người lâu chưa được gọi nhất ở trên. " + ("Bấm vào tên để gọi." if self.dang_dien_ra else ""),
            "da": "Người gọi lâu nhất buổi này ở trên.",
            "nhieu": "Từ 2 cuộc trong tuần và gấp rưỡi bình quân toàn đại đội trở lên.",
            "so": "Cuộc mới nhất ở trên. Bấm để ghi chú hoặc xoá cuộc ghi nhầm."}[ma])

        def truoc(q):
            return (dinh_dang_thoi_luong(q["buoi_truoc"][1]), "buổi trước", "xam") if q["buoi_truoc"][0] \
                else ("Chưa gọi", "buổi trước", "ho_phach")

        def tuan(q):
            return (f"{q['tuan'][0]} cuộc", f"tuần · {dinh_dang_thoi_luong(q['tuan'][1])}" if q["tuan"][0] else "tuần này",
                    "do" if q["goi_nhieu"] else "xam")

        def nguoi(q, cot):
            muc = q["danh_gia"].muc
            phu = f"{q['ky_hieu_don_vi']} · {q['danh_gia'].chu.split(' · ')[0]}"
            if q["may"]:
                phu = f"{q['ky_hieu_don_vi']} · đang gọi ở Máy {q['may']}"
            return Dong(q["id"], q["ho_ten"], phu, {"canh_bao": "do", "chu_y": "ho_phach"}.get(muc, "xam"), cot,
                        q["danh_gia"].giai_thich, mo=bool(q["may"]))

        if ma == "chua":
            khung = self.ds_nguoi
            dong = [nguoi(q, [truoc(q), tuan(q)]) for q in nhom[ma]]
        elif ma == "so":
            khung = self.ds_so
            dong = [Dong(c["id"], c["ho_ten"],
                         f"{c['bat_dau_luc'][11:16]}" + (f" · Máy {c['may']}" if c["may"] else "")
                         + f" · {ten_nguoi_nghe(c)}" + (f" · {c['ghi_chu']}" if c["ghi_chu"] else ""),
                         cot=[(dinh_dang_thoi_luong(c["thoi_luong"]), "", "xanh") if c["ket_qua"] == "da_goi"
                              else (KET_QUA_CUOC_GOI[c["ket_qua"]], "", "ho_phach")], goi_y=c["ghi_chu"])
                    for c in nhom[ma]]
        else:
            khung = self.ds_da
            dong = [nguoi(q, [(dinh_dang_thoi_luong(q["buoi_nay"][1]), "buổi này", "xanh") if q["buoi_nay"][0]
                              else ("Chưa gọi", "buổi này", "xam"), truoc(q), tuan(q)]) for q in nhom[ma]]
        khung.dat(dong)
        self.ngan.setCurrentWidget(khung if dong else self.trong)

    def _goi_tu_danh_sach(self) -> None:
        ma = self.ds_nguoi.ma_dang_chon()
        self.ds_nguoi.setCurrentItem(None)
        if not self.dang_dien_ra or ma is None:
            return
        ranh = next((m.so for m in self.may if m.cuoc is None), None)
        if ranh is None:
            hieu_ung.thong_bao(self, "thong_tin", "Chưa có máy rảnh",
                               "Bấm Thêm máy hoặc chờ một cuộc gọi kết thúc.")
            return
        self.mo_may(ranh, ma)

    def _xem_cuoc(self) -> None:
        ma = self.ds_so.ma_dang_chon()
        self.ds_so.setCurrentItem(None)
        cuoc = next((c for c in self._so if c["id"] == ma), None)
        if cuoc and HopThoaiCuocDaGhi(self.window(), self.kho, cuoc).exec():
            self.lam_moi()

    # ---------- đóng / mở buổi ----------
    def _ket_thuc_buoi(self) -> None:
        chua = sum(1 for q in self._ds if not q["buoi_nay"][0])
        try:
            if self.kho.cuoc_dang_goi(self.buoi["id"]):
                self.kho.ket_thuc_buoi(self.buoi["id"])  # báo lỗi "còn máy đang gọi"
            if not hoi_xac_nhan(self.window(), "Kết thúc buổi gọi?",
                                f"{self.buoi['so_nguoi']} người đã gọi, {chua} người chưa được gọi. "
                                "Có thể mở lại buổi nếu cần ghi thêm.", "Kết thúc buổi"):
                return
            self.kho.ket_thuc_buoi(self.buoi["id"])
        except ValueError as loi:
            bao_loi(self.window(), "Chưa kết thúc được buổi", str(loi))
            return
        self.lam_moi()
        hieu_ung.thong_bao(self, "thanh_cong", "Đã kết thúc buổi gọi",
                           f"{self.buoi['so_cuoc']} cuộc, tổng {dinh_dang_thoi_luong(self.buoi['tong_giay'])}.")

    def _mo_lai(self) -> None:
        try:
            self.kho.mo_lai_buoi(self.buoi["id"])
        except ValueError as loi:
            bao_loi(self.window(), "Chưa mở lại được", str(loi))
            return
        self._con_buoi = None
        self.da_mo_lai.emit(self.buoi["id"])
