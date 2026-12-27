"""Màn Thống kê: một câu nhận định, ba con số, hai biểu đồ và danh sách từng người, theo kỳ và đơn vị đang chọn."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien.bieu_do import BieuDoCot, BieuDoNgang, Muc
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh, do_combo_don_vi
from quanlygoidien.giao_dien.man_hinh.xuat_bao_cao import HopThoaiXuatBaoCao
from quanlygoidien.giao_dien.thanh_phan import NutBieuTuong, The, TheChiSo, TrangThaiTrong, nut, o_bang, tao_bang
from quanlygoidien.nghiep_vu import thong_ke_ky as tk
from quanlygoidien.nghiep_vu.danh_muc import QUAN_HE
from quanlygoidien.nghiep_vu.thoi_gian import cach_day, dinh_dang_phut, dinh_dang_thoi_luong, so_ngay_tu

SO_COT = 12          # số cột tối đa của biểu đồ diễn biến
NHOM = [("chua", "Chưa được gọi"), ("it", "Gọi ít"), ("nhieu", "Gọi nhiều"), ("tat_ca", "Tất cả")]


def _phan_tram(x: float) -> str:
    return f"{x:.0%}"


def _lech(nay: int, truoc: int, chu) -> str:
    """``+5 cuộc`` / ``−3 cuộc`` / ``bằng``."""
    return "bằng" if nay == truoc else ("+" if nay > truoc else "−") + chu(abs(nay - truoc))


class _NhomNut(QWidget):
    """Dãy nút chọn một (dạng thẻ lọc)."""

    def __init__(self, muc: list[tuple[str, str]], khi_doi):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(2)
        self._nhom = QButtonGroup(self)
        self.nut: dict[str, QPushButton] = {}
        for ma, chu in muc:
            b = nut(chu, "the_loc")
            b.setCheckable(True)
            b.clicked.connect(khi_doi)
            self._nhom.addButton(b)
            self.nut[ma] = b
            h.addWidget(b)

    def dang(self) -> str:
        return next((ma for ma, b in self.nut.items() if b.isChecked()), next(iter(self.nut)))

    def chon(self, ma: str) -> None:
        self.nut[ma].setChecked(True)


class _TheBieuDo(The):
    def __init__(self, tieu_de: str, bieu_do: QWidget):
        super().__init__(le=18)
        self.tieu_de = QLabel(tieu_de)
        self.tieu_de.setFont(phong(15, QFont.Weight.DemiBold))
        self.noi_dung.addWidget(self.tieu_de)
        self.noi_dung.addWidget(bieu_do)
        self.noi_dung.addStretch(1)


class ManHinhThongKe(ManHinh):
    TIEU_DE = "Thống kê"
    MO_TA = "Bấm vào cột hoặc tên đơn vị trên biểu đồ để xem riêng phần đó."

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self._cuoc: list[tk.Cuoc] = []
        self._ky: list[tk.Ky] = []
        self._nguoi: list[tk.Nguoi] = []
        self._dang_nap = False
        self._nhom_muon = "chua"        # nhóm cán bộ chọn xem; nhóm đó trống thì tạm hiện Tất cả
        self.nut_xuat = self.tieu_de.them_nut(nut("Xuất báo cáo", "chinh", "file-down"))
        self.nut_xuat.clicked.connect(self._xuat_bao_cao)
        self.than.setSpacing(16)
        self.than.addWidget(self._hang_loc())

        self.trong = The()
        khoi = TrangThaiTrong("chart-column", "Chưa có cuộc gọi nào để thống kê",
                              "Tổ chức một buổi gọi ở mục Buổi gọi, số liệu sẽ hiện ở đây.")
        self.trong.noi_dung.addWidget(khoi)
        self.than.addWidget(self.trong)
        self.noi_dung = QWidget()
        cot = QVBoxLayout(self.noi_dung)
        cot.setContentsMargins(0, 0, 0, 0)
        cot.setSpacing(16)
        self.than.addWidget(self.noi_dung)

        self.nhan_dinh = QLabel()
        self.nhan_dinh.setFont(phong(16, QFont.Weight.DemiBold))
        self.nhan_dinh.setWordWrap(True)
        cot.addWidget(self.nhan_dinh)

        self.s_nguoi = TheChiSo("Đã gọi về nhà", "users", "xanh")
        self.s_cuoc = TheChiSo("Số cuộc gọi", "phone-call", "cam")
        self.s_phut = TheChiSo("Bình quân mỗi đồng chí", "timer", "xanh")
        cot.addLayout(self._hang(self.s_nguoi, self.s_cuoc, self.s_phut))

        self.b_cot = BieuDoCot()
        self.b_cot.bam.connect(self._nhay)
        self.b_don_vi = BieuDoNgang(rong_nhan=140, rong_so=60, cao_dong=46)
        self.b_don_vi.bam.connect(self._chon_don_vi)
        self.t_cot, self.t_don_vi = _TheBieuDo("", self.b_cot), _TheBieuDo("Số người đã gọi theo đơn vị", self.b_don_vi)
        cot.addLayout(self._hang(self.t_cot, self.t_don_vi))
        cot.addWidget(self._khung_bang())
        self.than.addStretch(1)

    # ---------- bố cục ----------
    @staticmethod
    def _hang(*the: The) -> QHBoxLayout:
        """Các thẻ rộng bằng nhau trên một hàng."""
        h = QHBoxLayout()
        h.setSpacing(16)
        for t in the:
            t.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            h.addWidget(t, 1)
        return h

    def _hang_loc(self) -> QWidget:
        the = The(le=12)
        h = QHBoxLayout()
        h.setSpacing(8)
        the.noi_dung.addLayout(h)
        self.loai = _NhomNut(list(tk.LOAI_KY.items()), lambda: self._doi_loai())
        self.loai.chon("tuan")
        h.addWidget(self.loai)
        self.n_lui, self.n_toi = NutBieuTuong("arrow-left", "Kỳ trước"), NutBieuTuong("arrow-right", "Kỳ sau")
        self.n_lui.clicked.connect(lambda: self.o_ky.setCurrentIndex(self.o_ky.currentIndex() + 1))
        self.n_toi.clicked.connect(lambda: self.o_ky.setCurrentIndex(self.o_ky.currentIndex() - 1))
        self.o_ky = QComboBox()             # mới nhất ở trên
        self.o_ky.setMinimumWidth(275)
        self.o_ky.setMaxVisibleItems(16)
        self.o_ky.currentIndexChanged.connect(lambda _i: self._ve())
        for w in (self.n_lui, self.o_ky, self.n_toi):
            h.addWidget(w)
        h.addStretch(1)
        self.o_don_vi = QComboBox()
        self.o_don_vi.setMinimumWidth(160)
        self.o_don_vi.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.o_don_vi.currentIndexChanged.connect(lambda _i: self._ve())
        h.addWidget(self.o_don_vi)
        return the

    def _khung_bang(self) -> QWidget:
        the = The("Chi tiết từng người", le=18)
        h = QHBoxLayout()
        self.nhom = _NhomNut(NHOM, self._doi_nhom)
        h.addWidget(self.nhom)
        h.addStretch(1)
        self.giai_thich = QLabel()
        self.giai_thich.setFont(phong(12.5))
        self.giai_thich.setStyleSheet(f"color: {M.CHU_PHU};")
        h.addWidget(self.giai_thich)
        the.noi_dung.addLayout(h)
        self.bang = tao_bang(["STT", "Họ tên", "ĐV", "Số cuộc", "Bình quân mỗi cuộc", "Hay gọi cho",
                              "Lần gọi gần nhất"], cot_gian=1)
        for i, rong in ((0, 56), (2, 100), (3, 90), (4, 170), (5, 150), (6, 180)):
            self.bang.setColumnWidth(i, rong)
        self.bang.setMinimumHeight(420)
        self.het = TrangThaiTrong("circle-check", "Không có ai trong nhóm này")
        self.ngan = QStackedWidget()
        self.ngan.addWidget(self.bang)
        self.ngan.addWidget(self.het)
        the.noi_dung.addWidget(self.ngan)
        return the

    # ---------- nạp ----------
    def lam_moi(self) -> None:
        self._cuoc = self.kho.cuoc_goi_thong_ke()
        self._cac_buoi = self.kho.cac_buoi_goi()
        self._cay = self.kho.cay_don_vi()
        self._quan_nhan = self.kho.danh_sach_quan_nhan(chi_chien_si=True)
        co = any(c.da_goi for c in self._cuoc)
        self.trong.setVisible(not co)
        self.noi_dung.setVisible(co)
        self.nut_xuat.setVisible(co)
        self._dang_nap = True
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", self.o_don_vi.currentData(), chien_si=True)
        self._dang_nap = False
        self._doi_loai(self._ky_dang())

    def _ky_dang(self) -> tk.Ky | None:
        i = self.o_ky.currentIndex()
        return self._ky[len(self._ky) - 1 - i] if 0 <= i < len(self._ky) else None

    def _tao_ky(self, loai: str) -> list[tk.Ky]:
        return tk.cac_ky(loai, self._cuoc, self._cac_buoi, date.today())

    def _doi_loai(self, giu: tk.Ky | None = None) -> None:
        """Dựng lại danh sách kỳ. Giữ kỳ đang xem nếu còn; không thì kỳ gần nhất có cuộc gọi."""
        loai = self.loai.dang()
        self._ky = self._tao_ky(loai)
        i = next((i for i, k in enumerate(self._ky) if giu and (k.loai, k.tu, k.buoi_id) == (giu.loai, giu.tu, giu.buoi_id)),
                 None)
        if i is None:
            cuoi = next((c for c in reversed(self._cuoc) if c.da_goi), None)
            i = next((i for i in reversed(range(len(self._ky))) if cuoi and self._ky[i].chua(cuoi)), len(self._ky) - 1)
        self._dang_nap = True
        self.o_ky.clear()
        self.o_ky.addItems([k.nhan + (" (chưa hết)" if loai in ("tuan", "thang") and k.den > date.today() else "")
                            for k in reversed(self._ky)])
        self.o_ky.setCurrentIndex(len(self._ky) - 1 - i)
        self._dang_nap = False
        for w in (self.n_lui, self.n_toi):
            w.setVisible(loai != "tat_ca")
        self._ve()

    def _xuat_bao_cao(self) -> None:
        """Xuất đúng kỳ và đơn vị đang xem."""
        ky = self._ky_dang()
        if ky:
            HopThoaiXuatBaoCao(self.window(), self.kho, ky, self.o_don_vi.currentData()).exec()

    def _nhay(self, i: int) -> None:
        """Bấm một cột: xem đúng buổi / tuần đó."""
        ky = self._cot[i]
        self.loai.chon(ky.loai)
        self._doi_loai(ky)

    def _doi_nhom(self) -> None:
        self._nhom_muon = self.nhom.dang()
        self._do_bang()

    def _chon_don_vi(self, ma: int) -> None:
        self.o_don_vi.setCurrentIndex(max(0, self.o_don_vi.findData(ma)))

    # ---------- vẽ ----------
    def _ve(self) -> None:
        ky = self._ky_dang()
        if self._dang_nap or ky is None:
            return
        i = self.o_ky.currentIndex()
        self.n_lui.setEnabled(i < self.o_ky.count() - 1)
        self.n_toi.setEnabled(i > 0)
        don_vi = self.o_don_vi.currentData()
        nhanh = tk.nhanh_don_vi(self._cay)
        trong_dv = nhanh.get(don_vi) or set(nhanh)
        cuoc = [c for c in self._cuoc if c.don_vi_id in trong_dv]       # đúng đơn vị, mọi kỳ
        nguoi = [q for q in self._quan_nhan if q["don_vi_id"] in trong_dv]
        trong_ky = [c for c in cuoc if ky.chua(c)]
        vt = self._ky.index(ky)
        truoc = self._ky[vt - 1] if vt > 0 and ky.loai != "tat_ca" else None
        s = tk.tom_tat(trong_ky, len(nguoi))
        self._nguoi = tk.theo_nguoi(nguoi, trong_ky)
        self._chi_so(ky, s, tk.tom_tat([c for c in cuoc if truoc.chua(c)], len(nguoi)) if truoc else None)
        self._dien_bien(ky, cuoc, len(nguoi))
        thieu = self._don_vi(ky, don_vi)
        self.nhan_dinh.setText(tk.nhan_dinh(ky, s, thieu, date.today()))
        nen, mau = (M.HO_PHACH_NHAT, M.HO_PHACH) if s.chua_goi else (M.XANH_NHAT, M.XANH_DAM)
        self.nhan_dinh.setStyleSheet(f"background: {nen}; color: {mau}; border-radius: 10px; padding: 14px 18px;")
        self._do_bang()

    def _chi_so(self, ky: tk.Ky, s: tk.TomTat, t: tk.TomTat | None) -> None:
        so = f" so với {tk.KY_TRUOC[ky.loai]}" if t else ""
        self.s_nguoi.dat(f"{s.duoc_goi}/{s.quan_so}", f"{_phan_tram(s.ti_le)} quân số"
                         + (f" · {tk.KY_TRUOC[ky.loai]} {_phan_tram(t.ti_le)}" if t else ""))
        khong = f"{s.khong_nghe} cuộc gia đình không nghe máy"
        self.s_cuoc.dat(s.so_cuoc, _lech(s.so_cuoc, t.so_cuoc, lambda n: f"{n} cuộc") + so if t else khong)
        self.s_cuoc.setToolTip(khong)
        self.s_phut.dat(dinh_dang_phut(sum(n.tong_giay for n in self._nguoi) / (len(self._nguoi) or 1)),
                        f"mỗi cuộc {dinh_dang_thoi_luong(s.binh_quan_giay)}" if s.so_cuoc else "chưa có cuộc nào")

    def _dien_bien(self, ky: tk.Ky, cuoc: list[tk.Cuoc], quan_so: int) -> None:
        """Mỗi cột một buổi. Xem tháng / toàn bộ mà quá nhiều buổi thì mỗi cột một tuần. Phần đang xem tô cam."""
        self._cot = [k for k in self._tao_ky("buoi") if k.tu <= ky.den]
        if ky.loai == "buoi":           # nhiều buổi cùng ngày: dừng ở đúng buổi đang xem
            self._cot = self._cot[:next(i for i, k in enumerate(self._cot) if k.buoi_id == ky.buoi_id) + 1]
        theo_tuan = ky.loai in ("thang", "tat_ca") and sum(ky.giao(k) for k in self._cot) > SO_COT
        if theo_tuan:
            self._cot = [k for k in self._tao_ky("tuan") if k.tu <= ky.den]
        self._cot = self._cot[-SO_COT:]
        self.t_cot.tieu_de.setText(f"Số người đã gọi từng {'tuần' if theo_tuan else 'buổi'}")
        self.b_cot.dat([Muc(k.ngan, s.so_nguoi, str(s.so_nguoi),
                            f"<b>{k.nhan}</b><br>{s.so_nguoi} đồng chí đã gọi<br>{s.so_cuoc} cuộc, "
                            f"bình quân {dinh_dang_thoi_luong(s.binh_quan_giay)}/cuộc",
                            ma=i, noi=ky.loai != "tat_ca" and ky.giao(k))
                        for i, (k, s) in enumerate(tk.theo_ky(cuoc, self._cot, quan_so))])

    def _don_vi(self, ky: tk.Ky, chon: int | None) -> list[tuple[str, int]]:
        """Vẽ so sánh đơn vị; trả (tên đơn vị, số người chưa gọi) cho câu nhận định."""
        muc, thieu = [], []
        for d in tk.dong_don_vi(self._cay, chon):
            qs = sum(1 for q in self._quan_nhan if q["don_vi_id"] in d.don_vi)
            if not qs:          # ban chỉ huy: không có chiến sĩ
                continue
            s = tk.tom_tat([c for c in self._cuoc if c.don_vi_id in d.don_vi and ky.chua(c)], qs)
            muc.append(Muc(d.ten, s.duoc_goi, f"{s.duoc_goi}/{qs}",
                           f"<b>{d.ten}</b><br>{s.duoc_goi}/{qs} đồng chí đã gọi ({_phan_tram(s.ti_le)})<br>{s.so_cuoc} cuộc, "
                           f"bình quân {dinh_dang_thoi_luong(s.binh_quan_giay)}/cuộc", ma=d.id if d.mo_duoc else None,
                           noi=d.dang_chon, toi_da=qs))
            thieu.append((d.ten, s.chua_goi))
        self.b_don_vi.dat(muc)
        co_con = not any(m.noi for m in muc)        # đang xem một tiểu đội thì không nhận định về tiểu đội khác
        return thieu if co_con else []

    # ---------- bảng ----------
    def _do_bang(self) -> None:
        for ma, chu in NHOM:
            so = len(self._nguoi) if ma == "tat_ca" else sum(1 for n in self._nguoi if n.nhom == ma)
            self.nhom.nut[ma].setText(f"{chu} {so}")
        trong = not any(n.nhom == self._nhom_muon for n in self._nguoi)
        self.nhom.chon("tat_ca" if trong else self._nhom_muon)
        ma = self.nhom.dang()
        ds = [n for n in self._nguoi if ma in ("tat_ca", n.nhom)]
        if ma == "chua":
            ds.sort(key=lambda n: n.lan_cuoi or "")
        else:
            ds.sort(key=lambda n: (n.so_cuoc, n.tong_giay), reverse=ma != "it")
        self.giai_thich.setText({
            "chua": "Không có cuộc nào trong kỳ. Người lâu chưa gọi nhất ở trên.",
            "it": "Có gọi nhưng không quá nửa bình quân của kỳ.",
            "nhieu": "Từ 2 cuộc và gấp rưỡi bình quân của kỳ trở lên.",
            "tat_ca": "Người gọi nhiều nhất ở trên."}[ma])
        self.ngan.setCurrentWidget(self.bang if ds else self.het)
        hom_nay = date.today()
        self.bang.setRowCount(len(ds))
        for r, n in enumerate(ds):
            hay = n.quan_he.most_common(1)
            for c, chu in enumerate((
                    str(r + 1), n.ho_ten, n.don_vi, str(n.so_cuoc),
                    dinh_dang_thoi_luong(n.tong_giay / n.so_cuoc) if n.so_cuoc else "—",
                    f"{QUAN_HE.get(hay[0][0], 'Khác')} ({hay[0][1]})" if hay else "—", cach_day(so_ngay_tu(n.lan_cuoi, hom_nay)))):
                self.bang.setItem(r, c, o_bang(chu, dam=c == 1, phai=c in (3, 4)))
        for c in (3, 4):
            self.bang.horizontalHeaderItem(c).setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
