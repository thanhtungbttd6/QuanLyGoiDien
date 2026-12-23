"""Màn Thống kê: chọn kỳ (buổi / tuần / tháng / toàn bộ) và đơn vị; mọi số liệu, biểu đồ, bảng theo cùng bộ lọc."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QStackedWidget, QTableWidgetItem, QWidget,
)

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien.bieu_do import BieuDoCot, BieuDoNgang, LuoiDamNhat, Muc
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh, do_combo_don_vi
from quanlygoidien.giao_dien.thanh_phan import NutBieuTuong, The, TheChiSo, TrangThaiTrong, nut, tao_bang
from quanlygoidien.nghiep_vu import thong_ke_ky as tk
from quanlygoidien.nghiep_vu.danh_muc import QUAN_HE
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_thoi_luong, dinh_dang_thoi_luong_chu, so_ngay_tu

SO_BUOI_VE, SO_TUAN_VE = 12, 8
# số đo của hai biểu đồ diễn biến: (nhãn ở ô chọn, tên trong lời chú, đơn vị, cách lấy)
DO = [("Biểu đồ: số người", "Số người được gọi", "người", lambda s: s.so_nguoi),
      ("Biểu đồ: số cuộc", "Số cuộc gọi", "cuộc", lambda s: s.so_cuoc),
      ("Biểu đồ: thời gian", "Thời gian gọi (phút)", "phút", lambda s: round(s.tong_giay / 60))]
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
        super().__init__(tieu_de, le=18)
        self.noi_dung.setSpacing(6)
        self.mo_ta = QLabel()
        self.mo_ta.setFont(phong(12.5))
        self.mo_ta.setStyleSheet(f"color: {M.CHU_PHU};")
        self.mo_ta.setWordWrap(True)
        self.noi_dung.addWidget(self.mo_ta)
        self.noi_dung.addSpacing(4)
        self.noi_dung.addWidget(bieu_do)
        self.noi_dung.addStretch(1)


class ManHinhThongKe(ManHinh):
    TIEU_DE = "Thống kê"
    MO_TA = "Bấm vào cột buổi, cột tuần hoặc tên đơn vị trên biểu đồ để xem riêng phần đó."

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self._cuoc: list[tk.Cuoc] = []
        self._ky: list[tk.Ky] = []
        self._nguoi: list[tk.Nguoi] = []
        self._dang_nap = False
        self.than.setSpacing(16)
        self.than.addWidget(self._hang_loc())

        self.trong = The()
        khoi = TrangThaiTrong("chart-column", "Chưa có cuộc gọi nào để thống kê",
                              "Tổ chức một buổi gọi ở mục Buổi gọi, số liệu sẽ hiện ở đây.")
        self.trong.noi_dung.addWidget(khoi)
        self.than.addWidget(self.trong)
        self.noi_dung = QWidget()
        luoi = QGridLayout(self.noi_dung)
        luoi.setContentsMargins(0, 0, 0, 0)
        luoi.setSpacing(16)
        for c in range(12):
            luoi.setColumnStretch(c, 1)
            luoi.setColumnMinimumWidth(c, 1)
        self.than.addWidget(self.noi_dung)

        self.s_nguoi = TheChiSo("Được gọi", "users", "xanh")
        self.s_chua = TheChiSo("Chưa được gọi", "phone-missed", "ho_phach")
        self.s_cuoc = TheChiSo("Số cuộc gọi", "phone-call", "cam")
        self.s_gio = TheChiSo("Tổng thời gian gọi", "timer", "xanh")
        for i, s in enumerate((self.s_nguoi, self.s_chua, self.s_cuoc, self.s_gio)):
            s.so.setFont(phong_tieu_de(27))      # đủ chỗ cho "123 giờ 45 phút"
            luoi.addWidget(s, 0, i * 3, 1, 3)

        self.b_buoi, self.b_tuan = BieuDoCot(), BieuDoCot()
        self.b_buoi.bam.connect(lambda i: self._nhay("buoi", i))
        self.b_tuan.bam.connect(lambda i: self._nhay("tuan", i))
        self.t_buoi, self.t_tuan = _TheBieuDo("Theo buổi", self.b_buoi), _TheBieuDo("Theo tuần", self.b_tuan)
        luoi.addWidget(self.t_buoi, 1, 0, 1, 7)
        luoi.addWidget(self.t_tuan, 1, 7, 1, 5)

        self.b_don_vi = BieuDoNgang(rong_nhan=150, rong_so=52, rong_phai=92, cao_dong=46)
        self.b_don_vi.bam.connect(self._chon_don_vi)
        self.b_luoi = LuoiDamNhat()
        self.t_don_vi = _TheBieuDo("So sánh các đơn vị", self.b_don_vi)
        self.t_luoi = _TheBieuDo("Tỷ lệ được gọi của từng đơn vị qua các tuần", self.b_luoi)
        luoi.addWidget(self.t_don_vi, 2, 0, 1, 6)
        luoi.addWidget(self.t_luoi, 2, 6, 1, 6)

        self.b_so_cuoc, self.b_dai = BieuDoCot(180), BieuDoCot(180)
        self.b_quan_he = BieuDoNgang(rong_nhan=100, rong_so=44, cao_dong=32)
        self.t_so_cuoc = _TheBieuDo("Mỗi người gọi mấy cuộc", self.b_so_cuoc)
        self.t_quan_he = _TheBieuDo("Gọi cho ai", self.b_quan_he)
        self.t_dai = _TheBieuDo("Mỗi cuộc dài bao lâu", self.b_dai)
        for i, t in enumerate((self.t_so_cuoc, self.t_quan_he, self.t_dai)):
            luoi.addWidget(t, 3, i * 4, 1, 4)
        luoi.addWidget(self._khung_bang(), 4, 0, 1, 12)
        for w in self.noi_dung.findChildren(The, options=Qt.FindChildOption.FindDirectChildrenOnly):
            w.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)   # cột đều theo lưới 12
            w.setMinimumWidth(1)
        self.than.addStretch(1)

    # ---------- bố cục ----------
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
        self.o_do = QComboBox()
        self.o_do.addItems([d[0] for d in DO])
        self.o_do.currentIndexChanged.connect(lambda _i: self._ve())
        h.addWidget(self.o_do)
        self.o_don_vi = QComboBox()
        self.o_don_vi.setMinimumWidth(160)
        self.o_don_vi.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.o_don_vi.currentIndexChanged.connect(lambda _i: self._ve())
        h.addWidget(self.o_don_vi)
        return the

    def _khung_bang(self) -> QWidget:
        the = The("Chi tiết từng người", le=18)
        h = QHBoxLayout()
        self.nhom = _NhomNut(NHOM, lambda: self._do_bang())
        self.nhom.chon("chua")
        h.addWidget(self.nhom)
        h.addStretch(1)
        self.giai_thich = QLabel()
        self.giai_thich.setFont(phong(12.5))
        self.giai_thich.setStyleSheet(f"color: {M.CHU_PHU};")
        h.addWidget(self.giai_thich)
        the.noi_dung.addLayout(h)
        self.bang = tao_bang(["STT", "Họ tên", "ĐV", "Số cuộc", "Tổng thời gian", "TB mỗi cuộc",
                              "Hay gọi cho", "Lần gọi gần nhất"], cot_gian=1)
        for i, rong in ((0, 56), (2, 90), (3, 90), (4, 130), (5, 110), (6, 130), (7, 180)):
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
        self._quan_nhan = self.kho.danh_sach_quan_nhan()
        co = any(c.da_goi for c in self._cuoc)
        self.trong.setVisible(not co)
        self.noi_dung.setVisible(co)
        self._dang_nap = True
        do_combo_don_vi(self.o_don_vi, self.kho, "Toàn đại đội", self.o_don_vi.currentData())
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

    def _nhay(self, loai: str, ma: int) -> None:
        self.loai.chon(loai)
        self._doi_loai((self._ve_buoi if loai == "buoi" else self._ve_tuan)[ma])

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
        self._chi_so(ky, tk.tom_tat(trong_ky, len(nguoi)),
                     tk.tom_tat([c for c in cuoc if truoc.chua(c)], len(nguoi)) if truoc else None)
        self._dien_bien(ky, cuoc, len(nguoi))
        self._don_vi(ky, don_vi)
        self._nguoi = tk.theo_nguoi(nguoi, trong_ky)
        self._phan_bo(trong_ky)
        self._do_bang()

    def _chi_so(self, ky: tk.Ky, s: tk.TomTat, t: tk.TomTat | None) -> None:
        so = f" so với {tk.KY_TRUOC[ky.loai]}" if t else ""
        nguoi = lambda n: f"{n} người"  # noqa: E731
        self.s_nguoi.dat(f"{s.duoc_goi}/{s.quan_so}", f"{_phan_tram(s.ti_le)} quân số"
                         + (f" · {_phan_tram(t.ti_le)} {tk.KY_TRUOC[ky.loai]}" if t else ""))
        self.s_chua.dat(s.chua_goi, _lech(s.chua_goi, t.chua_goi, nguoi) + so if t else "không có cuộc nào trong kỳ")
        khong = f"{s.khong_nghe} cuộc không nghe máy"
        self.s_cuoc.dat(s.so_cuoc, _lech(s.so_cuoc, t.so_cuoc, lambda n: f"{n} cuộc") + so if t else khong)
        self.s_cuoc.setToolTip(khong)
        self.s_gio.dat(dinh_dang_thoi_luong_chu(s.tong_giay), f"TB {dinh_dang_thoi_luong(s.binh_quan_giay)}/cuộc"
                       + (f" · {tk.KY_TRUOC[ky.loai]} {dinh_dang_thoi_luong(t.binh_quan_giay)}" if t and t.so_cuoc else ""))

    def _dien_bien(self, ky: tk.Ky, cuoc: list[tk.Cuoc], quan_so: int) -> None:
        """Các buổi, các tuần gần nhất tính đến kỳ đang xem; phần thuộc kỳ đang xem tô cam."""
        self._ve_buoi = [k for k in self._tao_ky("buoi") if k.tu <= ky.den]
        if ky.loai == "buoi":           # nhiều buổi cùng ngày: dừng ở đúng buổi đang xem
            self._ve_buoi = self._ve_buoi[:next(i for i, k in enumerate(self._ve_buoi) if k.buoi_id == ky.buoi_id) + 1]
        self._ve_buoi = self._ve_buoi[-SO_BUOI_VE:]
        self._ve_tuan = [k for k in self._tao_ky("tuan") if k.tu <= ky.den][-SO_TUAN_VE:]
        for the, bd, cac, ten in ((self.t_buoi, self.b_buoi, self._ve_buoi, "buổi"),
                                  (self.t_tuan, self.b_tuan, self._ve_tuan, "tuần")):
            ds = tk.theo_ky(cuoc, cac, quan_so)
            _n, ten_do, don_vi_do, lay = DO[self.o_do.currentIndex()]
            muc = [Muc(k.ngan, lay(s), str(lay(s)),
                       f"<b>{k.nhan}</b><br>{s.so_nguoi} người được gọi<br>{s.so_cuoc} cuộc, "
                       f"{dinh_dang_thoi_luong_chu(s.tong_giay)}<br>TB {dinh_dang_thoi_luong(s.binh_quan_giay)}/cuộc",
                       ma=i, noi=ky.loai != "tat_ca" and ky.giao(k)) for i, (k, s) in enumerate(ds)]
            tb = sum(m.gia_tri for m in muc) / len(muc) if muc else 0
            the.mo_ta.setText(f"{ten_do}, {len(muc)} {ten} gần nhất" if ky.loai == "tat_ca" or ky.den >= date.today()
                              else f"{ten_do}, {len(muc)} {ten} tính đến kỳ đang xem")
            bd.dat(muc, (tb, f"bình quân {tb:.0f} {don_vi_do}") if len(muc) > 1 else None)

    def _don_vi(self, ky: tk.Ky, chon: int | None) -> None:
        dong = tk.dong_don_vi(self._cay, chon)
        muc, hang, o = [], [], []
        for d in dong:
            qs = sum(1 for q in self._quan_nhan if q["don_vi_id"] in d.don_vi)
            cua = [c for c in self._cuoc if c.don_vi_id in d.don_vi]
            s = tk.tom_tat([c for c in cua if ky.chua(c)], qs)
            tb = f"{s.so_cuoc / qs:.1f}".replace(".", ",") if qs else "0"
            muc.append(Muc(d.ten, s.duoc_goi, _phan_tram(s.ti_le),
                           f"<b>{d.ten}</b><br>{s.duoc_goi}/{qs} người được gọi, còn {s.chua_goi} người chưa<br>"
                           f"{s.so_cuoc} cuộc, {dinh_dang_thoi_luong_chu(s.tong_giay)}<br>"
                           f"TB {dinh_dang_thoi_luong(s.binh_quan_giay)}/cuộc", ma=d.id if d.mo_duoc else None,
                           noi=d.dang_chon, toi_da=qs, phu=f"{s.duoc_goi}/{qs} người", phai=f"{tb} cuộc/người"))
            hang.append(d.ten)
            o.append([(t.ti_le, f"<b>{d.ten}</b> · {k.nhan}<br>{t.duoc_goi}/{qs} người được gọi, {t.so_cuoc} cuộc")
                      for k, t in tk.theo_ky(cua, self._ve_tuan, qs)])
        self.t_don_vi.mo_ta.setText("Thanh nhạt là quân số, thanh đậm là số người được gọi trong kỳ")
        self.b_don_vi.dat(muc)
        self.t_luoi.mo_ta.setText("Ô càng đậm, tỷ lệ người được gọi trong tuần càng cao")
        self.b_luoi.dat(hang, [k.ngan for k in self._ve_tuan], o,
                        {i for i, k in enumerate(self._ve_tuan) if ky.loai != "tat_ca" and ky.giao(k)})

    def _phan_bo(self, trong_ky: list[tk.Cuoc]) -> None:
        self.t_so_cuoc.mo_ta.setText("Số người theo số cuộc trong kỳ")
        self.b_so_cuoc.dat([Muc(f"{n} cuộc", so, str(so), f"{so} người gọi {n} cuộc trong kỳ")
                            for n, so in tk.phan_bo_so_cuoc(self._nguoi)])
        qh = tk.theo_quan_he(trong_ky)
        tong = sum(n for _q, n, _g in qh) or 1
        self.t_quan_he.mo_ta.setText("Số cuộc theo quan hệ với chiến sĩ")
        self.b_quan_he.dat([Muc(QUAN_HE.get(q, "Khác"), n, str(n), f"{n} cuộc, {_phan_tram(n / tong)} tổng số<br>"
                                f"{dinh_dang_thoi_luong_chu(g)}, TB {dinh_dang_thoi_luong(g / n)}/cuộc")
                            for q, n, g in qh])
        self.t_dai.mo_ta.setText("Số cuộc theo thời lượng (phút)")
        self.b_dai.dat([Muc(n, so, str(so), f"{so} cuộc dài {n} phút") for n, so in tk.phan_bo_thoi_luong(trong_ky)]
                       if any(c.da_goi for c in trong_ky) else [])

    # ---------- bảng ----------
    def _do_bang(self) -> None:
        for ma, chu in NHOM:
            so = len(self._nguoi) if ma == "tat_ca" else sum(1 for n in self._nguoi if n.nhom == ma)
            self.nhom.nut[ma].setText(f"{chu} {so}")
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
            ngay = so_ngay_tu(n.lan_cuoi, hom_nay)
            gan = "Chưa có cuộc nào" if ngay is None else "Hôm nay" if ngay <= 0 else f"{ngay} ngày trước"
            hay = n.quan_he.most_common(1)
            for c, chu in enumerate((
                    str(r + 1), n.ho_ten, n.don_vi, str(n.so_cuoc), dinh_dang_thoi_luong(n.tong_giay) if n.so_cuoc else "—",
                    dinh_dang_thoi_luong(n.tong_giay / n.so_cuoc) if n.so_cuoc else "—",
                    f"{QUAN_HE.get(hay[0][0], 'Khác')} ({hay[0][1]})" if hay else "—", gan)):
                o = QTableWidgetItem(chu)
                if c == 1:
                    o.setFont(phong(14, QFont.Weight.DemiBold))
                elif c in (3, 4, 5):
                    o.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.bang.setItem(r, c, o)
        for c in (3, 4, 5):
            self.bang.horizontalHeaderItem(c).setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
