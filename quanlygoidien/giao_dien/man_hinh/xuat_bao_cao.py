"""Hộp thoại xuất báo cáo của kỳ đang xem: điền phần thể thức (nhớ cho lần sau), chọn Word hoặc Excel, lưu rồi mở file."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import QCheckBox, QFileDialog, QGridLayout, QLabel, QLineEdit, QVBoxLayout

from quanlygoidien import bao_cao
from quanlygoidien.bao_cao import noi_dung
from quanlygoidien.bao_cao.mo_hinh import TheThuc
from quanlygoidien.cau_hinh import thu_muc_bao_cao
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import HopThoai, bao_loi, nhan_tieu_de_truong
from quanlygoidien.giao_dien.thanh_phan import nut
from quanlygoidien.nghiep_vu.thong_ke_ky import Ky

# khoá lưu trong sổ ("bao_cao_" + tên trường của TheThuc) → (nhãn, ví dụ)
TRUONG = {
    "cap_tren": ("Đơn vị cấp trên", "Ví dụ: Tiểu đoàn 1"),
    "dia_danh": ("Địa danh", "Ví dụ: Hà Nội"),
    "chuc_vu_ky": ("Chức vụ người ký", ""),
    "nguoi_ky": ("Cấp bậc, họ tên người ký", "Để trống để ghi tay"),
}


def mo_tep(duong_dan: Path) -> bool:
    """Mở bằng Word / Excel cài sẵn trên máy."""
    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(duong_dan)))


class HopThoaiXuatBaoCao(HopThoai):
    def __init__(self, cha, kho: Kho, ky: Ky, don_vi_id: int | None = None):
        super().__init__(cha, "Xuất báo cáo", "file-down", "cam", rong=600)
        self.kho, self.ky, self.don_vi_id = kho, ky, don_vi_id
        bc = noi_dung.lap(kho, ky, don_vi_id)
        tom_tat = QLabel(f"{bc.ky}\n{bc.pham_vi}: {bc.tom_tat}")
        tom_tat.setFont(phong(14, QFont.Weight.DemiBold))
        tom_tat.setTextFormat(Qt.TextFormat.PlainText)
        tom_tat.setWordWrap(True)
        tom_tat.setStyleSheet(f"background: {M.XANH_NHAT}; color: {M.XANH_DAM}; border-radius: 8px; padding: 12px 14px;")
        self.than.addWidget(tom_tat)

        luoi = QGridLayout()
        luoi.setHorizontalSpacing(14)
        luoi.setVerticalSpacing(12)
        self.o: dict[str, QLineEdit] = {}
        mac_dinh = TheThuc()
        for i, (ma, (nhan, vi_du)) in enumerate(TRUONG.items()):
            o = QLineEdit(kho.lay_thong_tin(f"bao_cao_{ma}", getattr(mac_dinh, ma)))
            o.setPlaceholderText(vi_du)
            o.setMaxLength(80)
            self.o[ma] = o
            cot = QVBoxLayout()
            cot.setSpacing(5)
            cot.addWidget(nhan_tieu_de_truong(nhan))
            cot.addWidget(o)
            luoi.addLayout(cot, i // 2, i % 2)
        self.than.addLayout(luoi)
        self.o_kem = QCheckBox("Kèm sổ ghi từng cuộc gọi (có số điện thoại gia đình, ghi chú)")
        self.o_kem.setFont(phong(14))
        self.o_kem.setChecked(kho.lay_thong_tin("bao_cao_kem_so", "1") == "1")
        self.o_kem.setVisible(bc.so_goi is not None)
        self.than.addWidget(self.o_kem)

        self.them_nut(nut("Huỷ", "nhe")).clicked.connect(self.reject)
        self.nut_excel = self.them_nut(nut("Xuất Excel", "", "file-spreadsheet"))
        self.nut_excel.clicked.connect(lambda: self.chon_noi_luu("xlsx"))
        self.nut_word = self.them_nut(nut("Xuất Word", "chinh", "file-down"))
        self.nut_word.clicked.connect(lambda: self.chon_noi_luu("docx"))
        self.nut_word.setDefault(True)
        self._ten_file = ("DU-LIEU-MAU-" if kho.la_mau else "") + bc.ten_file

    def chon_noi_luu(self, duoi: str) -> None:
        thu_muc = Path(self.kho.lay_thong_tin("bao_cao_thu_muc"))
        if not thu_muc.is_absolute() or not thu_muc.is_dir():       # lần đầu, hoặc USB đã rút
            thu_muc = thu_muc_bao_cao()
        ten = bao_cao.DINH_DANG[duoi]
        dich, _ = QFileDialog.getSaveFileName(self, f"Lưu báo cáo {ten}", str(thu_muc / f"{self._ten_file}.{duoi}"),
                                              f"File {ten} (*.{duoi})")
        if dich:
            self.xuat_ra(Path(dich if dich.lower().endswith(f".{duoi}") else f"{dich}.{duoi}"))

    def xuat_ra(self, dich: Path) -> bool:
        tt = TheThuc(**{ma: o.text().strip() for ma, o in self.o.items()})
        kem = self.o_kem.isChecked()
        try:
            bao_cao.xuat(noi_dung.lap(self.kho, self.ky, self.don_vi_id, kem), tt, dich)
        except (OSError, ValueError) as loi:
            bao_loi(self, "Chưa xuất được báo cáo", str(loi) if isinstance(loi, ValueError) else
                    "Không ghi được vào nơi đã chọn. Ổ đĩa hoặc USB còn chỗ và cho ghi không?")
            return False
        for ma in TRUONG:
            self.kho.dat_thong_tin(f"bao_cao_{ma}", getattr(tt, ma))
        self.kho.dat_thong_tin("bao_cao_kem_so", "1" if kem else "0")
        self.kho.dat_thong_tin("bao_cao_thu_muc", str(dich.parent))
        self.accept()
        mo_duoc = mo_tep(dich)
        hieu_ung.thong_bao(self.parentWidget() or self, "thanh_cong", "Đã xuất báo cáo",
                           dich.name if mo_duoc else f"File lưu ở {dich}")
        return True
