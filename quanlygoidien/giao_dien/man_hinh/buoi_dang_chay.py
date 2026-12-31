"""Buổi gọi đang diễn ra khi cán bộ ở màn khác: thẻ cam ở góc màn hình; hỏi lưu hoặc huỷ khi tắt phần mềm."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from quanlygoidien.giao_dien import bieu_tuong, hieu_ung
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import HopThoai, hoi_xac_nhan
from quanlygoidien.giao_dien.man_hinh.dieu_hanh import ManHinhDieuHanh
from quanlygoidien.giao_dien.thanh_phan import nut
from quanlygoidien.nghiep_vu.buoi_goi import dong_ho, khung_gio
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_thoi_luong


class TheBuoiDangChay(QFrame):
    """Thẻ cam góc dưới bên trái, nằm trên thanh điều hướng nên không che nội dung. Bấm: quay lại màn điều hành."""

    RONG, LE, CHAN = 220, 14, 142     # CHAN: chừa nút chuyển sổ, dòng phiên bản và nút loa
    bam = Signal()

    def __init__(self, cua_so: QWidget):
        super().__init__(cua_so)
        self.setObjectName("theDangChay")
        self.setStyleSheet(f"QFrame#theDangChay {{ background: {M.CAM}; border: 1px solid {M.CAM_DAM}; border-radius: 12px; }}"
                           f"QFrame#theDangChay:hover {{ background: {M.CAM_DAM}; }} QLabel {{ color: white; }}")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Bấm để quay lại buổi gọi")
        hang = QHBoxLayout(self)
        hang.setContentsMargins(14, 12, 10, 12)
        hang.setSpacing(12)
        bt = QLabel()
        bt.setPixmap(bieu_tuong.anh("phone-call", "#FFFFFF", 22))
        hang.addWidget(bt, 0, Qt.AlignmentFlag.AlignTop)
        cot = QVBoxLayout()
        cot.setSpacing(1)
        n, self.n_phu = QLabel("Đang có buổi gọi"), QLabel()
        n.setFont(phong(15, QFont.Weight.Bold))
        self.n_phu.setFont(phong(13, QFont.Weight.DemiBold))
        cot.addWidget(n)
        cot.addWidget(self.n_phu)
        hang.addLayout(cot, 1)
        mui = QLabel()
        mui.setPixmap(bieu_tuong.anh("chevron-right", "#FFFFFF", 18))
        hang.addWidget(mui)
        self.hide()

    def cap_nhat(self, dieu_hanh: ManHinhDieuHanh, dang_o_man_khac: bool) -> None:
        """Gọi mỗi giây và khi đổi màn. Lấy từ màn điều hành đang chạy ngầm, không đọc CSDL."""
        if not (dieu_hanh.dang_dien_ra and dang_o_man_khac):
            self.hide()
            return
        luc = datetime.now()
        dang = [m for m in dieu_hanh.may if m.cuoc]
        het = [str(m.so) for m in dang if dong_ho(m.cuoc, luc).muc == "het_gio"]
        con = (khung_gio(dieu_hanh.buoi)[1] - luc).total_seconds()
        self.n_phu.setText(f"Máy {', '.join(het)} đã hết giờ" if het else "\n".join((
            f"{len(dang)} máy đang gọi" if dang else "Chưa có máy nào gọi",
            f"Buổi còn {dinh_dang_thoi_luong(con)}" if con > 0 else "Buổi đã quá giờ")))
        self.dat_cho()
        if self.isHidden():
            self.show()
            self.raise_()
            hieu_ung.hien_dan(self, 220)

    def dat_cho(self) -> None:
        self.setFixedWidth(self.RONG)
        self.adjustSize()
        self.move(self.LE, self.parentWidget().height() - self.height() - self.CHAN)

    def mouseReleaseEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.bam.emit()
        super().mouseReleaseEvent(e)


class HopThoaiTatPhanMem(HopThoai):
    """Tắt phần mềm khi buổi chưa kết thúc: ``viec`` = luu | huy | rỗng (ở lại)."""

    def __init__(self, cha, buoi: dict, so_dang_goi: int):
        super().__init__(cha, "Buổi gọi chưa kết thúc", "phone-call", "cam", rong=560)
        self.viec = ""
        self._tong = buoi["so_cuoc"] + so_dang_goi
        chu = f"\"{buoi['ten']}\" đã ghi {buoi['so_cuoc']} cuộc"
        chu += f", còn {so_dang_goi} máy đang gọi." if so_dang_goi else "."
        chu += "\nHãy lưu hoặc huỷ buổi gọi trước khi tắt phần mềm."
        if so_dang_goi:
            chu += " Khi lưu, các máy đang gọi được ghi thời gian đến lúc này."
        n = QLabel(chu)
        n.setTextFormat(Qt.TextFormat.PlainText)
        n.setWordWrap(True)
        n.setFont(phong(14))
        n.setStyleSheet(f"color: {M.CHU_PHU}; border: none;")
        self.than.addWidget(n)
        huy = nut("Huỷ buổi gọi", "nhe", "trash-2")
        huy.clicked.connect(self._huy)
        self.chan.insertWidget(0, huy)
        self.them_nut(nut("Ở lại", "")).clicked.connect(self.reject)
        self.b_luu = self.them_nut(nut("Lưu buổi gọi và tắt", "chinh", "check"))
        self.b_luu.clicked.connect(lambda: self._xong("luu"))
        self.b_luu.setDefault(True)

    def _xong(self, viec: str) -> None:
        self.viec = viec
        self.accept()

    def _huy(self) -> None:
        if hoi_xac_nhan(self, "Huỷ hẳn buổi gọi này?",
                        f"{self._tong} cuộc gọi của buổi sẽ bị xoá khỏi sổ. Không hoàn tác được." if self._tong
                        else "Buổi chưa có cuộc gọi nào sẽ bị xoá khỏi sổ.", "Huỷ buổi và tắt", nguy_hiem=True):
            self._xong("huy")
