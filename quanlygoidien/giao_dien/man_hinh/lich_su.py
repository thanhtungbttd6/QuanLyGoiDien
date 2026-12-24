"""Lịch sử cuộc gọi, nhìn theo từng chiến sĩ: bên trái ai cần quan tâm, bên phải chuyện gọi về nhà của người đó."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QButtonGroup, QComboBox, QHBoxLayout, QLabel, QLineEdit, QStackedWidget, QVBoxLayout, QWidget

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.bieu_do import BieuDoCot, Muc
from quanlygoidien.giao_dien.chu_de import M, phong, phong_nhan, phong_tieu_de
from quanlygoidien.giao_dien.danh_sach_nguoi import DanhSachNguoi, Dong
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh, do_combo_don_vi
from quanlygoidien.giao_dien.man_hinh.hop_thoai_goi import HopThoaiCuocDaGhi
from quanlygoidien.giao_dien.man_hinh.may_goi import ten_nguoi_nghe
from quanlygoidien.giao_dien.thanh_phan import The, TrangThaiTrong, nut
from quanlygoidien.nghiep_vu import so_dien_thoai
from quanlygoidien.nghiep_vu.danh_muc import KET_QUA_CUOC_GOI, NHAN_CAP_BAC, QUAN_HE
from quanlygoidien.nghiep_vu.thoi_gian import THU, dinh_dang_thoi_luong, tuan_chua
from quanlygoidien.nghiep_vu.van_ban import khoa_so_khop

SO_TUAN = 8
_TONG = {"canh_bao": "do", "chu_y": "ho_phach", "on": "xam"}
_NEN = {"canh_bao": (M.DO_NHAT, M.DO), "chu_y": (M.HO_PHACH_NHAT, M.HO_PHACH), "on": (M.XANH_NHAT, M.XANH_DAM)}


def _cach_day(so_ngay: int | None) -> str:
    return "Chưa gọi lần nào" if so_ngay is None else "Hôm nay" if so_ngay <= 0 else f"{so_ngay} ngày trước"


class _SoLieu(QWidget):
    """Nhãn nhỏ và một giá trị đậm."""

    def __init__(self, nhan: str):
        super().__init__()
        cot = QVBoxLayout(self)
        cot.setContentsMargins(0, 0, 0, 0)
        cot.setSpacing(1)
        n = QLabel(nhan)
        n.setFont(phong_nhan(12.5))
        n.setStyleSheet(f"color: {M.CHU_PHU};")
        cot.addWidget(n)
        self.gia_tri = QLabel()
        self.gia_tri.setFont(phong(16, QFont.Weight.Bold))
        cot.addWidget(self.gia_tri)


class ManHinhLichSu(ManHinh):
    TIEU_DE = "Lịch sử cuộc gọi"
    MO_TA = "Chọn một chiến sĩ để xem đã gọi về cho ai, khi nào. Người cần quan tâm xếp lên đầu."

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self._ds: list[dict] = []
        self._cuoc: list[dict] = []
        self._so: dict[int, str] = {}
        self._dang_xem: dict | None = None
        self.than.setSpacing(16)
        hang = QHBoxLayout()
        hang.setSpacing(16)
        hang.addWidget(self._khung_danh_sach(), 5)
        hang.addWidget(self._khung_chi_tiet(), 8)
        self.than.addLayout(hang, 1)

    # ---------- bố cục ----------
    def _khung_danh_sach(self) -> QWidget:
        the = The(le=14)
        the.noi_dung.setSpacing(10)
        hang = QHBoxLayout()
        hang.setSpacing(2)
        self.nhom = QButtonGroup(self)
        self.b_can, self.b_tat_ca = nut("Cần quan tâm", "the_loc"), nut("Tất cả", "the_loc")
        for b in (self.b_can, self.b_tat_ca):
            b.setCheckable(True)
            b.clicked.connect(lambda _=False: self._loc())
            self.nhom.addButton(b)
            hang.addWidget(b)
        self.b_can.setChecked(True)
        hang.addStretch(1)
        the.noi_dung.addLayout(hang)
        loc = QHBoxLayout()
        loc.setSpacing(8)
        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Tên hoặc số điện thoại")
        self.o_tim.setClearButtonEnabled(True)
        self.o_tim.addAction(bieu_tuong.icon("search", M.CHU_MO, 16), QLineEdit.ActionPosition.LeadingPosition)
        self.o_tim.textChanged.connect(self._tim)
        loc.addWidget(self.o_tim, 3)
        self.o_don_vi = QComboBox()
        self.o_don_vi.setMinimumWidth(110)
        self.o_don_vi.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.o_don_vi.currentIndexChanged.connect(lambda _i: self._loc())
        loc.addWidget(self.o_don_vi, 2)
        the.noi_dung.addLayout(loc)
        self.ds = DanhSachNguoi([])
        self.ds.setMinimumHeight(400)
        self.ds.currentItemChanged.connect(lambda *_: self._mo_nguoi())
        self.ds_trong = TrangThaiTrong("heart-handshake", "Không có ai trong mục này",
                                       "Chiến sĩ lâu chưa gọi, gọi thưa hẳn đi hoặc có ghi chú sẽ hiện ở đây.")
        self.ngan_ds = QStackedWidget()
        self.ngan_ds.addWidget(self.ds)
        self.ngan_ds.addWidget(self.ds_trong)
        the.noi_dung.addWidget(self.ngan_ds, 1)
        return the

    def _khung_chi_tiet(self) -> QWidget:
        the = The(le=20)
        self.ngan = QStackedWidget()
        self.ngan.addWidget(TrangThaiTrong("user-round", "Chọn một chiến sĩ",
                                           "Bấm vào tên ở danh sách bên trái, hoặc chọn mục Tất cả."))
        w = QWidget()
        cot = QVBoxLayout(w)
        cot.setContentsMargins(0, 0, 0, 0)
        cot.setSpacing(14)
        dau = QVBoxLayout()
        dau.setSpacing(2)
        self.n_ten = QLabel()
        self.n_ten.setFont(phong_tieu_de(24))
        dau.addWidget(self.n_ten)
        self.n_phu = QLabel()
        self.n_phu.setFont(phong(13.5))
        self.n_phu.setStyleSheet(f"color: {M.CHU_PHU};")
        dau.addWidget(self.n_phu)
        cot.addLayout(dau)
        self.n_dau_hieu = QLabel()
        self.n_dau_hieu.setFont(phong(14, QFont.Weight.DemiBold))
        self.n_dau_hieu.setTextFormat(Qt.TextFormat.PlainText)
        self.n_dau_hieu.setWordWrap(True)
        cot.addWidget(self.n_dau_hieu)

        so = QHBoxLayout()
        so.setSpacing(16)
        self.s_gan, self.s_thang, self.s_ai = _SoLieu("Gọi gần nhất"), _SoLieu("4 tuần qua"), _SoLieu("Hay gọi cho")
        for s in (self.s_gan, self.s_thang, self.s_ai):
            so.addWidget(s, 1)
        cot.addLayout(so)

        self.n_tuan = n = QLabel(f"Số cuộc mỗi tuần, {SO_TUAN} tuần gần nhất")
        n.setFont(phong_nhan(12.5))
        n.setStyleSheet(f"color: {M.CHU_PHU};")
        cot.addWidget(n)
        self.bieu_do = BieuDoCot(110)
        cot.addWidget(self.bieu_do)

        ghi = QHBoxLayout()
        ghi.setSpacing(8)
        self.o_ghi_chu = QLineEdit()
        self.o_ghi_chu.setPlaceholderText("Ghi chú về chiến sĩ: hoàn cảnh gia đình, điều cần lưu ý, đã gặp gỡ khi nào…")
        self.o_ghi_chu.returnPressed.connect(self._luu_ghi_chu)
        self.o_ghi_chu.textChanged.connect(self._doi_ghi_chu)
        ghi.addWidget(self.o_ghi_chu, 1)
        self.b_luu = nut("Lưu ghi chú", "phu", "check")
        self.b_luu.clicked.connect(self._luu_ghi_chu)
        ghi.addWidget(self.b_luu)
        cot.addLayout(ghi)

        self.ds_cuoc = DanhSachNguoi([146], "pencil")
        self.ds_cuoc.setMinimumHeight(180)
        self.ds_cuoc.itemClicked.connect(lambda _o: self._sua_cuoc())
        self.ds_cuoc.setToolTip("Bấm một cuộc để ghi chú hoặc xoá cuộc ghi nhầm")
        cot.addWidget(self.ds_cuoc, 1)
        self.chua_co = TrangThaiTrong("phone-off", "Sổ chưa có cuộc gọi nào của chiến sĩ này",
                                      "Nên gặp hỏi thăm, kiểm tra đã đăng ký số người thân chưa.")
        cot.addWidget(self.chua_co, 1)
        self.ngan.addWidget(w)
        the.noi_dung.addWidget(self.ngan, 1)
        return the

    # ---------- nạp ----------
    def lam_moi(self) -> None:
        self._ds = self.kho.danh_sach_quan_tam()
        self._so = self.kho.chu_tim_kiem()
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", self.o_don_vi.currentData(), chien_si=True)
        self._loc()

    def xem(self, quan_nhan_id: int) -> None:
        """Mở thẳng một chiến sĩ (từ Tổng quan)."""
        self.o_tim.clear()
        self.o_don_vi.setCurrentIndex(0)
        self.lam_moi()
        if not any(q["id"] == quan_nhan_id and q["dau_hieu"] for q in self._ds):
            self.b_tat_ca.setChecked(True)
            self._loc()
        self.ds.chon(quan_nhan_id)

    def _tim(self) -> None:
        if self.o_tim.text().strip():       # tìm thì tìm trong mọi người
            self.b_tat_ca.setChecked(True)
        self._loc()

    def _loc(self) -> None:
        chu = khoa_so_khop(self.o_tim.text())
        so = so_dien_thoai.chuan_hoa(self.o_tim.text()) if any(k.isdigit() for k in chu) else ""
        dv = self.o_don_vi.currentData()
        nhanh = set(self.kho.id_nhanh(dv)) if dv else None
        ds = [q for q in self._ds if (nhanh is None or q["don_vi_id"] in nhanh)
              and (chu in khoa_so_khop(q["ho_ten"]) or bool(so) and so in self._so.get(q["id"], ""))]
        can = [q for q in ds if q["dau_hieu"]]
        self.b_can.setText(f"Cần quan tâm {len(can)}")
        self.b_tat_ca.setText(f"Tất cả {len(ds)}")
        ds = can if self.b_can.isChecked() else ds
        self.ds.dat([Dong(q["id"], q["ho_ten"], f"{q['ky_hieu_don_vi']} · "
                          + (q["dau_hieu"][0].ngan if q["dau_hieu"] else f"gọi {_cach_day(q['so_ngay']).lower()}"
                             if q["so_ngay"] is not None else "chưa có cuộc gọi"),
                          _TONG[q["muc_quan_tam"]], goi_y="\n".join(d.chu for d in q["dau_hieu"])) for q in ds])
        self.ngan_ds.setCurrentIndex(0 if ds else 1)
        if ds and self.ds.ma_dang_chon() is None:
            self.ds.blockSignals(True)
            self.ds.setCurrentRow(0)
            self.ds.blockSignals(False)
        self._mo_nguoi()

    # ---------- một chiến sĩ ----------
    def _mo_nguoi(self) -> None:
        ma = self.ds.ma_dang_chon()
        q = next((q for q in self._ds if q["id"] == ma), None)
        self.ngan.setCurrentIndex(1 if q else 0)
        doi_nguoi = not q or not self._dang_xem or self._dang_xem["id"] != ma
        self._dang_xem = q
        if not q:
            return
        self._cuoc = self.kho.cuoc_goi_cua_nguoi(ma)
        self.n_ten.setText(q["ho_ten"])
        self.n_phu.setText(" · ".join(x for x in (NHAN_CAP_BAC.get(q["cap_bac"], q["cap_bac"]), q["chuc_vu"],
                                                  q["ky_hieu_don_vi"], q["que_quan"]) if x))
        nen, mau = _NEN[q["muc_quan_tam"]]
        self.n_dau_hieu.setText("\n".join(d.chu for d in q["dau_hieu"]) or "Gọi về nhà bình thường")
        self.n_dau_hieu.setStyleSheet(f"background: {nen}; color: {mau}; border-radius: 8px; padding: 10px 14px;")
        self.s_gan.gia_tri.setText(_cach_day(q["so_ngay"]))
        so, giay = q["so_cuoc_ky"], q["tong_giay_ky"]
        self.s_thang.gia_tri.setText(f"{so} cuộc, TB {dinh_dang_thoi_luong(giay / so)}" if so else "0 cuộc")
        da = [c for c in self._cuoc if c["ket_qua"] == "da_goi"]
        dem: dict[str, int] = {}
        for c in da:
            dem[c["quan_he"]] = dem.get(c["quan_he"], 0) + 1
        nhieu = max(dem, key=dem.get, default=None)
        self.s_ai.gia_tri.setText(f"{QUAN_HE.get(nhieu, 'Khác')} ({dem[nhieu]}/{len(da)} cuộc)" if nhieu is not None else "—")
        self._ve_tuan(da)
        if doi_nguoi or not self.b_luu.isEnabled():     # đang gõ dở ghi chú thì giữ nguyên
            self.o_ghi_chu.setText(q["ghi_chu"])
        self._doi_ghi_chu()
        for w in (self.n_tuan, self.bieu_do, self.ds_cuoc):
            w.setVisible(bool(self._cuoc))
        self.chua_co.setVisible(not self._cuoc)
        self.ds_cuoc.dat([self._dong_cuoc(c) for c in self._cuoc])

    def _ve_tuan(self, da: list[dict]) -> None:
        dau, _ = tuan_chua(date.today())
        muc = []
        for i in reversed(range(SO_TUAN)):
            tu = dau - timedelta(days=7 * i)
            den = tu + timedelta(days=6)
            so = sum(1 for c in da if tu.isoformat() <= c["bat_dau_luc"][:10] <= den.isoformat())
            muc.append(Muc(f"{tu:%d/%m}", so, str(so), f"Tuần {tu:%d/%m} – {den:%d/%m}: {so} cuộc", noi=i == 0))
        self.bieu_do.dat(muc)

    @staticmethod
    def _dong_cuoc(c: dict) -> Dong:
        ngay = date.fromisoformat(c["bat_dau_luc"][:10])
        cot = (dinh_dang_thoi_luong(c["thoi_luong"]), "", "xanh") if c["ket_qua"] == "da_goi" \
            else (KET_QUA_CUOC_GOI[c["ket_qua"]], "", "ho_phach")
        return Dong(c["id"], ten_nguoi_nghe(c) or so_dien_thoai.dinh_dang(c["so_dien_thoai"]),
                    f"{THU[ngay.weekday()]} {ngay:%d/%m/%Y}, {c['bat_dau_luc'][11:16]}"
                    + (f" · {c['ghi_chu']}" if c["ghi_chu"] else ""), cot=[cot], goi_y=c["ghi_chu"])

    # ---------- thao tác ----------
    def _doi_ghi_chu(self) -> None:
        self.b_luu.setEnabled(bool(self._dang_xem) and self.o_ghi_chu.text().strip() != self._dang_xem["ghi_chu"])

    def _luu_ghi_chu(self) -> None:
        q = self._dang_xem
        if not q or not self.b_luu.isEnabled():
            return
        q["ghi_chu"] = self.o_ghi_chu.text().strip()
        self.kho.dat_ghi_chu_quan_nhan(q["id"], q["ghi_chu"])
        self._doi_ghi_chu()
        hieu_ung.thong_bao(self, "thanh_cong", "Đã lưu ghi chú", q["ho_ten"])

    def _sua_cuoc(self) -> None:
        ma = self.ds_cuoc.ma_dang_chon()
        self.ds_cuoc.setCurrentItem(None)
        cuoc = next((c for c in self._cuoc if c["id"] == ma), None)
        if cuoc and HopThoaiCuocDaGhi(self.window(), self.kho, cuoc).exec():
            self.lam_moi()
