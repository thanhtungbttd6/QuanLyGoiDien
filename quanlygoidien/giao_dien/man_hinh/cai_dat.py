"""Cài đặt: đơn vị, quy định buổi gọi, khi nào cần quan tâm, âm thanh, sao lưu. Sửa ô nào lưu ngay ô đó."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QSpinBox, QWidget,
)

from quanlygoidien.cau_hinh import thu_muc_sao_luu
from quanlygoidien.du_lieu import sao_luu
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import am_thanh, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import bao_loi, hoi_xac_nhan
from quanlygoidien.giao_dien.man_hinh.co_so import ManHinh
from quanlygoidien.giao_dien.thanh_phan import Chip, The, nut
from quanlygoidien.nghiep_vu import buoi_goi as quy_tac


def _mo_ta(chu: str) -> QLabel:
    n = QLabel(chu)
    n.setWordWrap(True)
    n.setFont(phong(13))
    n.setStyleSheet(f"color: {M.CHU_PHU};")
    return n


class ManHinhCaiDat(ManHinh):
    TIEU_DE = "Cài đặt"
    MO_TA = "Sửa ô nào, phần mềm lưu ngay ô đó."
    da_doi_don_vi = Signal()
    da_doi_am_thanh = Signal()
    da_khoi_phuc = Signal()
    tao_lai_mau = Signal()

    def __init__(self, kho: Kho, parent=None):
        super().__init__(kho, parent)
        self._dang_nap = False
        self.da_luu = self.tieu_de.them_nut(Chip("Đã lưu", "xanh"))
        self.da_luu.hide()
        self._an = QTimer(self, singleShot=True, interval=1800)
        self._an.timeout.connect(self.da_luu.hide)
        luoi = QGridLayout()
        luoi.setSpacing(16)
        luoi.setColumnStretch(0, 1)
        luoi.setColumnStretch(1, 1)

        self.o_ten, self.o_can_bo = QLineEdit(), QLineEdit()
        self.o_ten.setPlaceholderText("Ví dụ: Đại đội 1")
        self.o_can_bo.setPlaceholderText("Ví dụ: ctv Nguyễn Văn A")
        for o in (self.o_ten, self.o_can_bo):
            o.setMaxLength(80)
        self.o_ten.editingFinished.connect(self._luu_ten)
        self.o_can_bo.editingFinished.connect(self._luu_can_bo)
        luoi.addWidget(self._the("Đơn vị", [("Tên đại đội", self.o_ten), ("Cán bộ ghi sổ", self.o_can_bo)],
                                 "Tên cán bộ được ghi kèm mỗi cuộc gọi."), 0, 0)

        self.o_toan = self._o_so(5, quy_tac.PHUT_TOAN_BUOI_TOI_DA, " phút", "phut_toan_buoi", 5)
        self.o_moi = self._o_so(1, quy_tac.PHUT_MOI_CUOC_TOI_DA, " phút", "phut_moi_cuoc")
        luoi.addWidget(self._the("Buổi gọi", [("Thời gian toàn buổi", self.o_toan), ("Mỗi cuộc gọi", self.o_moi)],
                                 "Dùng cho các buổi tạo mới. Khi chọn người gọi vẫn đổi được thời gian của riêng cuộc đó."), 0, 1)

        self.o_chu_y = self._o_so(2, 60, " ngày", "nguong_chu_y")
        self.o_canh_bao = self._o_so(3, 120, " ngày", "nguong_canh_bao")
        luoi.addWidget(self._the("Khi nào cần quan tâm", [("Chú ý khi chưa gọi quá", self.o_chu_y),
                                                          ("Cần gặp ngay khi quá", self.o_canh_bao)],
                                 "Tính từ lần gọi về nhà gần nhất của chiến sĩ."), 1, 0)

        self.o_am = QCheckBox("Bật âm báo hết giờ và thông báo")
        self.o_am.setFont(phong(14))
        self.o_am.toggled.connect(self._luu_am)
        thu = nut("Nghe thử âm hết giờ", "", "volume-2")
        thu.clicked.connect(lambda: am_thanh.bao_het_gio(1))
        the = self._the("Âm thanh", [], "")
        the.noi_dung.insertWidget(1, self.o_am)
        the.noi_dung.insertWidget(2, thu, 0, Qt.AlignmentFlag.AlignLeft)
        luoi.addWidget(the, 1, 1)

        luoi.addWidget(self._the_so_mau() if kho.la_mau else self._the_sao_luu(), 2, 0, 1, 2)
        self.than.addLayout(luoi)
        self.than.addStretch(1)

    # ---------- bố cục ----------
    def _the_so_mau(self) -> The:
        """Sổ mẫu không sao lưu, khôi phục: tránh lẫn với bản sao lưu của sổ thật."""
        the = self._the("Dữ liệu mẫu", [], "")
        hang = QHBoxLayout()
        hang.setSpacing(8)
        hang.addWidget(_mo_ta("Tên, số điện thoại ở đây đều là giả, tách riêng với dữ liệu thật của đơn vị. "
                              "Sao lưu và khôi phục chỉ dùng khi ở dữ liệu thật."), 1)
        b = nut("Tạo lại dữ liệu mẫu", "", "history")
        b.clicked.connect(self._hoi_tao_lai)
        hang.addWidget(b)
        the.noi_dung.insertLayout(1, hang)
        return the

    def _hoi_tao_lai(self) -> None:
        if hoi_xac_nhan(self.window(), "Tạo lại dữ liệu mẫu?", "Những gì đã nhập thử trong dữ liệu mẫu sẽ mất. "
                        "Dữ liệu thật không bị ảnh hưởng.", "Tạo lại"):
            self.tao_lai_mau.emit()

    def _the_sao_luu(self) -> The:
        the = self._the("Sao lưu dữ liệu", [], "")
        hang = QHBoxLayout()
        hang.setSpacing(8)
        self.n_sao_luu = _mo_ta("")
        hang.addWidget(self.n_sao_luu, 1)
        self.b_khoi_phuc = nut("Khôi phục từ bản sao lưu", "", "history")
        self.b_khoi_phuc.clicked.connect(self.chon_khoi_phuc)
        hang.addWidget(self.b_khoi_phuc)
        b = nut("Sao lưu ngay", "chinh", "download")
        b.clicked.connect(self.chon_sao_luu)
        hang.addWidget(b)
        the.noi_dung.insertLayout(1, hang)
        return the

    @staticmethod
    def _the(tieu_de: str, truong: list[tuple[str, QWidget]], mo_ta: str) -> The:
        the = The(tieu_de)
        the.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)   # hai cột rộng bằng nhau
        for nhan, o in truong:
            hang = QHBoxLayout()
            hang.setSpacing(12)
            n = QLabel(nhan)
            n.setFont(phong(14))
            hang.addWidget(n, 1)
            hang.addWidget(o, 2 if isinstance(o, QLineEdit) else 0)
            the.noi_dung.addLayout(hang)
        if mo_ta:
            the.noi_dung.addWidget(_mo_ta(mo_ta))
        the.noi_dung.addStretch(1)
        return the

    def _o_so(self, tu: int, den: int, duoi: str, khoa: str, buoc: int = 1) -> QWidget:
        """Ô số có nút trừ / cộng. ``o.so`` là QSpinBox; đổi trị thì lưu vào ``khoa``."""
        o = QWidget()
        h = QHBoxLayout(o)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        o.so = QSpinBox()
        o.so.setRange(tu, den)
        o.so.setSingleStep(buoc)
        o.so.setSuffix(duoi)
        o.so.setFixedWidth(104)
        o.so.setKeyboardTracking(False)
        o.so.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        o.so.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for chu, x in (("−", -1), ("+", 1)):
            b = nut(chu)
            b.setFixedSize(38, 38)
            b.setStyleSheet("padding: 0; font-size: 18px;")
            b.setAutoRepeat(True)
            b.clicked.connect(lambda _=False, n=x: o.so.stepBy(n))
            h.addWidget(b)
        h.insertWidget(1, o.so)
        o.so.valueChanged.connect(lambda v: self._luu_so(khoa, v))
        return o

    # ---------- nạp / lưu ----------
    def lam_moi(self) -> None:
        self._dang_nap = True
        lay = self.kho.lay_thong_tin
        ten = self.kho.ten_don_vi()
        self.o_ten.setText("" if ten == self.kho.TEN_DAI_DOI_MAC_DINH else ten)      # chưa đặt tên: để ô trống
        self.o_can_bo.setText(self.kho.nguoi_dang_dung)
        self.o_toan.so.setValue(int(lay("phut_toan_buoi", str(quy_tac.PHUT_TOAN_BUOI_MAC_DINH))))
        self.o_moi.so.setValue(int(lay("phut_moi_cuoc", str(quy_tac.PHUT_MOI_CUOC_MAC_DINH))))
        chu_y, canh_bao = self.kho.nguong_ngay()
        self.o_chu_y.so.setValue(chu_y)
        self.o_canh_bao.so.setValue(canh_bao)
        self.o_am.setChecked(lay("am_thanh", "1") == "1")
        if not self.kho.la_mau:
            luc = lay("sao_luu_luc")
            self.n_sao_luu.setText(
                (f"Lần gần nhất: {datetime.fromisoformat(luc):%H:%M ngày %d/%m/%Y}. " if luc else "Chưa sao lưu lần nào. ")
                + "Nên chép bản sao lưu ra USB mỗi tuần.")
        self._dang_nap = False

    def _bao_da_luu(self) -> None:
        self.da_luu.show()
        self._an.start()

    def _luu_ten(self) -> None:
        dd = self.kho.dai_doi()
        ten = self.o_ten.text().strip()
        if ten == dd["ten"]:
            return
        if not ten:
            self.lam_moi()
            return
        try:
            so = re.search(r"\d+$", ten)            # đặt tên lần đầu: "Đại đội 3" → ký hiệu c3
            self.kho.sua_don_vi(dd["id"], ten, f"c{so[0]}" if so and dd["ky_hieu"] == "c" else dd["ky_hieu"])
        except ValueError as loi:
            self.o_ten.setText(dd["ten"])
            bao_loi(self.window(), "Chưa đổi được tên", str(loi))
            return
        self.da_doi_don_vi.emit()
        self._bao_da_luu()

    def _luu_can_bo(self) -> None:
        ten = self.o_can_bo.text().strip()
        if ten != self.kho.nguoi_dang_dung:
            self.kho.dat_thong_tin("can_bo_ghi_so", ten)
            self.kho.nap_cai_dat()
            self._bao_da_luu()

    def _luu_so(self, khoa: str, v: int) -> None:
        if self._dang_nap:
            return
        self.kho.dat_thong_tin(khoa, str(v))
        # giữ các cặp hợp lý: mỗi cuộc không dài hơn buổi, "cần gặp ngay" luôn muộn hơn "chú ý"
        if khoa == "phut_toan_buoi":
            self.o_moi.so.setValue(min(self.o_moi.so.value(), v))
        elif khoa == "phut_moi_cuoc":
            self.o_toan.so.setValue(max(self.o_toan.so.value(), v))
        elif khoa == "nguong_chu_y":
            self.o_canh_bao.so.setValue(max(self.o_canh_bao.so.value(), v + 1))
        elif khoa == "nguong_canh_bao":
            self.o_chu_y.so.setValue(min(self.o_chu_y.so.value(), v - 1))
        self._bao_da_luu()

    def _luu_am(self, bat: bool) -> None:
        if self._dang_nap:
            return
        self.kho.dat_thong_tin("am_thanh", "1" if bat else "0")
        am_thanh.dat_bat(bat)
        self.da_doi_am_thanh.emit()
        self._bao_da_luu()

    # ---------- sao lưu ----------
    def chon_sao_luu(self) -> None:
        dich, _ = QFileDialog.getSaveFileName(self, "Lưu bản sao lưu", str(thu_muc_sao_luu() / sao_luu.ten_goi_y()),
                                              "Bản sao lưu (*.db)")
        if dich:
            self.sao_luu_ra(Path(dich))

    def sao_luu_ra(self, dich: Path) -> None:
        try:
            sao_luu.sao_luu(self.kho, dich)
        except (OSError, sqlite3.Error, ValueError) as loi:
            chu = str(loi) if isinstance(loi, ValueError) else "Không ghi được vào nơi đã chọn. USB còn chỗ và cho ghi không?"
            bao_loi(self.window(), "Chưa sao lưu được", chu)
            return
        self.lam_moi()
        hieu_ung.thong_bao(self, "thanh_cong", "Đã sao lưu", dich.name)

    def chon_khoi_phuc(self) -> None:
        nguon, _ = QFileDialog.getOpenFileName(self, "Chọn bản sao lưu", str(thu_muc_sao_luu()), "Bản sao lưu (*.db)")
        if nguon:
            self.khoi_phuc_tu(Path(nguon))

    def khoi_phuc_tu(self, nguon: Path) -> None:
        try:
            if self.kho.buoi_dang_dien_ra():
                raise ValueError("Đang có buổi gọi diễn ra. Hãy kết thúc buổi trước khi khôi phục.")
            t = sao_luu.xem_ban_sao(nguon)
            den = f", đến ngày {datetime.fromisoformat(t['den']):%d/%m/%Y}" if t["den"] else ""
            if not hoi_xac_nhan(self.window(), "Khôi phục từ bản sao lưu?",
                                f"Bản này có {t['quan_nhan']} quân nhân, {t['cuoc_goi']} cuộc gọi{den}. Nó sẽ thay toàn bộ "
                                "sổ đang dùng. Sổ hiện tại được tự lưu lại trước khi thay.", "Khôi phục", nguy_hiem=True):
                return
            cu = sao_luu.khoi_phuc(self.kho, nguon)
        except (OSError, sqlite3.Error, ValueError) as loi:
            bao_loi(self.window(), "Chưa khôi phục được",
                    str(loi) if isinstance(loi, ValueError) else "Không đọc được file đã chọn.")
            return
        self.lam_moi()
        self.da_khoi_phuc.emit()
        hieu_ung.thong_bao(self, "thanh_cong", "Đã khôi phục dữ liệu", f"Sổ cũ lưu ở {cu.name}")
