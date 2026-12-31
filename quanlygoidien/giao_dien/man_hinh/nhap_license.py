"""Màn hình nhập license key ở lần mở đầu tiên trên máy khách."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QEventLoop, Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget

from quanlygoidien.cau_hinh import TEN_PHAN_MEM
from quanlygoidien.giao_dien import bieu_tuong
from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
from quanlygoidien.giao_dien.hop_thoai import nhan_tieu_de_truong
from quanlygoidien.giao_dien.thanh_phan import The, nut


def o_nhieu_dong(cao: int | None = None) -> QPlainTextEdit:
    """Ô hiện / dán license key."""
    o = QPlainTextEdit()
    o.setFont(phong(14))
    o.setTabChangesFocus(True)
    o.setStyleSheet(f"QPlainTextEdit {{ background: {M.THE}; border: 1px solid {M.VIEN}; border-radius: 8px; padding: 6px; }}"
                    f"QPlainTextEdit:focus {{ border-color: {M.CAM}; }}")
    if cao:
        o.setFixedHeight(cao)
    return o


class CuaSoKichHoat(QWidget):
    """``dung`` nhận key và trả về đúng hay sai, ``luu`` lưu key đã đúng."""

    def __init__(self, uuid: str, dung: Callable[[str], bool], luu: Callable[[str], object]):
        super().__init__()
        self._dung, self._luu = dung, luu
        self.da_kich_hoat = False
        self._vong = QEventLoop(self)
        self.setObjectName("cuaSoKichHoat")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(f"QWidget#cuaSoKichHoat {{ background: {M.NEN}; }}")
        self.setWindowTitle(f"Kích hoạt – {TEN_PHAN_MEM}")
        self.setMinimumSize(780, 600)
        self.resize(900, 640)
        ngoai = QVBoxLayout(self)
        the = The(le=30)
        the.setFixedWidth(700)
        ngoai.addStretch(1)
        ngoai.addWidget(the, 0, Qt.AlignmentFlag.AlignHCenter)
        ngoai.addStretch(1)
        cot = the.noi_dung
        cot.setSpacing(10)

        dau = QHBoxLayout()
        dau.setSpacing(16)
        logo = QLabel()
        logo.setFixedSize(56, 56)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(bieu_tuong.anh("phone-call", "#FFFFFF", 28))
        logo.setStyleSheet(f"background: {M.CAM}; border-radius: 16px;")
        dau.addWidget(logo)
        chu = QVBoxLayout()
        chu.setSpacing(2)
        ten = QLabel("Kích hoạt phần mềm")
        ten.setFont(phong_tieu_de(26))
        mo_ta = QLabel("Mỗi license key chỉ dùng cho một máy. Kích hoạt một lần, không cần mạng.")
        mo_ta.setFont(phong(13.5))
        mo_ta.setStyleSheet(f"color: {M.CHU_PHU};")
        chu.addWidget(ten)
        chu.addWidget(mo_ta)
        dau.addLayout(chu, 1)
        cot.addLayout(dau)
        cot.addSpacing(10)

        cot.addWidget(nhan_tieu_de_truong("1. Gửi UUID của máy này cho người cung cấp phần mềm"))
        hang = QHBoxLayout()
        hang.setSpacing(8)
        self.o_uuid = QLineEdit(uuid or "Không đọc được UUID của máy")
        self.o_uuid.setReadOnly(True)
        self.o_uuid.setAccessibleName("UUID của máy")
        hang.addWidget(self.o_uuid, 1)
        self.b_chep = nut("Sao chép", "", "copy")
        self.b_chep.setEnabled(bool(uuid))
        self.b_chep.clicked.connect(self._chep)
        hang.addWidget(self.b_chep)
        cot.addLayout(hang)
        cot.addSpacing(8)

        cot.addWidget(nhan_tieu_de_truong("2. Dán license key nhận được, hoặc chọn file license.key"))
        self.o_key = o_nhieu_dong(104)
        self.o_key.setAccessibleName("License key")
        self.o_key.setPlaceholderText("XXXXXX-XXXXXX-XXXXXX-…")
        self.o_key.textChanged.connect(self._dang_go)
        cot.addWidget(self.o_key)
        self.n_loi = QLabel()
        self.n_loi.setFont(phong(13))
        self.n_loi.setWordWrap(True)
        self.n_loi.setFixedHeight(42)
        self.n_loi.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.n_loi.setStyleSheet(f"color: {M.DO};")
        cot.addWidget(self.n_loi)
        chan = QHBoxLayout()
        chan.setSpacing(8)
        chon = nut("Chọn file key", "", "folder-open")
        chon.clicked.connect(self._chon_file)
        chan.addWidget(chon)
        chan.addStretch(1)
        thoat = nut("Thoát", "nhe")
        thoat.clicked.connect(self.close)
        chan.addWidget(thoat)
        self.b_kich_hoat = nut("Kích hoạt", "chinh", "key-round")
        self.b_kich_hoat.setEnabled(False)
        self.b_kich_hoat.setDefault(True)
        self.b_kich_hoat.clicked.connect(self.kich_hoat)
        chan.addWidget(self.b_kich_hoat)
        cot.addLayout(chan)

    def chay(self) -> bool:
        """Chờ tới khi kích hoạt xong hoặc người dùng đóng cửa sổ."""
        app = QApplication.instance()
        app.setQuitOnLastWindowClosed(False)
        self.show()
        self._vong.exec()
        app.setQuitOnLastWindowClosed(True)
        return self.da_kich_hoat

    def closeEvent(self, e):  # noqa: N802
        self._vong.quit()
        super().closeEvent(e)

    def _dang_go(self) -> None:
        self.n_loi.setText("")
        self.b_kich_hoat.setEnabled(bool(self.o_key.toPlainText().strip()))

    def _chep(self) -> None:
        QApplication.clipboard().setText(self.o_uuid.text())
        self.b_chep.setText(" Đã sao chép")

    def _chon_file(self) -> None:
        file, _ = QFileDialog.getOpenFileName(self, "Chọn file license", "", "License key (*.key *.txt)")
        if file:
            self.nap_file(Path(file))

    def nap_file(self, file: Path) -> None:
        try:
            self.o_key.setPlainText(file.read_text(encoding="utf-8-sig").strip())
        except (OSError, UnicodeDecodeError):
            self.n_loi.setText("Không đọc được file này.")
            return
        self.kich_hoat()

    def kich_hoat(self) -> None:
        key = self.o_key.toPlainText().strip()
        if not self._dung(key):
            self.n_loi.setText("Key không đúng với máy này. Hãy kiểm tra đã dán đủ key, và key được tạo từ đúng UUID ở trên.")
            return
        try:
            self._luu(key)
        except OSError as loi:
            self.n_loi.setText(f"Không lưu được key: {loi.strerror or loi}")
            return
        self.da_kich_hoat = True
        self.close()
