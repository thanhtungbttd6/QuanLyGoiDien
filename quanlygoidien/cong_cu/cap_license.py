"""Cấp license key cho máy khách. Chỉ chạy trên máy của người cung cấp phần mềm (không nằm trong bản gửi khách).

Mở cửa sổ:   bấm đúp cap-license.bat, hoặc  python -m quanlygoidien.cong_cu.cap_license
Dòng lệnh:   python -m quanlygoidien.cong_cu.cap_license --uuid <UUID> --khach "Tên khách" --ra license.key

Lần đầu chạy, công cụ sinh một cặp khoá. Khoá bí mật nằm ngoài thư mục mã nguồn, không bao giờ đưa lên GitHub hay gửi
cho khách. Mất khoá này thì không cấp thêm được key cho các bản đã gửi.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import secrets
import sys
from datetime import datetime
from pathlib import Path

from quanlygoidien.cau_hinh import MA_PHAN_MEM, thu_muc_ung_dung
from quanlygoidien.nghiep_vu import ban_quyen as bq

FILE_BI_MAT = "khoa-bi-mat.txt"
FILE_SO = "da-cap.csv"
FILE_CONG_KHAI = Path(__file__).resolve().parents[1] / "khoa_cong_khai.py"


def thu_muc_khoa() -> Path:
    thu_muc = thu_muc_ung_dung(f"{MA_PHAN_MEM}-CapLicense")
    thu_muc.mkdir(parents=True, exist_ok=True)
    return thu_muc


def nap_khoa(thu_muc: Path) -> bytes:
    """Đọc khoá bí mật, chưa có thì sinh mới. Không bao giờ ghi đè khoá đã có."""
    file = thu_muc / FILE_BI_MAT
    if not file.exists():
        with file.open("x", encoding="ascii") as f:
            f.write(secrets.token_hex(32))
    try:
        bi_mat = bytes.fromhex(file.read_text(encoding="ascii").strip())
    except ValueError:
        bi_mat = b""
    if len(bi_mat) != 32:
        raise ValueError(f"File khoá bí mật bị hỏng: {file}")
    return bi_mat


def _mo_rong(bi_mat: bytes) -> tuple[int, bytes]:
    bam = hashlib.sha512(bi_mat).digest()
    so = int.from_bytes(bam[:32], "little")
    return so & ((1 << 254) - 8) | (1 << 254), bam[32:]


def khoa_cong_khai(bi_mat: bytes) -> bytes:
    return bq.nen_diem(bq.nhan(_mo_rong(bi_mat)[0], bq.DIEM_GOC))


def ky(bi_mat: bytes, noi_dung: bytes) -> bytes:
    """Ký Ed25519 theo RFC 8032."""
    so, tien_to = _mo_rong(bi_mat)
    cong_khai = khoa_cong_khai(bi_mat)
    r = bq.bam_so(tien_to + noi_dung)
    diem = bq.nen_diem(bq.nhan(r, bq.DIEM_GOC))
    k = bq.bam_so(diem + cong_khai + noi_dung)
    return diem + ((r + k * so) % bq.BAC).to_bytes(32, "little")


def tao_key(bi_mat: bytes, uuid: str) -> str:
    if not bq.uuid_chuan(uuid):
        raise ValueError("UUID chưa đúng mẫu, ví dụ 4C4C4544-0051-3510-8052-B4C04F4A3732.")
    return bq.viet_key(ky(bi_mat, bq.thong_diep(uuid)))


def ghi_khoa_cong_khai(bi_mat: bytes) -> None:
    """Ghi khoá công khai vào mã nguồn để đóng gói cùng phần mềm."""
    FILE_CONG_KHAI.write_text('"""File tự sinh khi đóng gói, không sửa tay, không đưa lên git."""\n\n'
                              f'KHOA_CONG_KHAI = "{khoa_cong_khai(bi_mat).hex()}"\n', encoding="utf-8")


def ghi_so(thu_muc: Path, khach: str, uuid: str, key: str) -> None:
    """Ghi sổ các key đã cấp, mở được bằng Excel."""
    file = thu_muc / FILE_SO
    moi = not file.exists()
    with file.open("a", encoding="utf-8-sig" if moi else "utf-8", newline="") as f:
        ghi = csv.writer(f)
        if moi:
            ghi.writerow(("Thời gian", "Khách hàng", "UUID", "License key"))
        ghi.writerow((f"{datetime.now():%d/%m/%Y %H:%M}", khach, bq.uuid_chuan(uuid), key))


def tao_cua_so(thu_muc: Path, bi_mat: bytes):
    """Cửa sổ dán UUID, tạo key, sao chép hoặc lưu file gửi khách."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

    from quanlygoidien.giao_dien.chu_de import M, phong, phong_tieu_de
    from quanlygoidien.giao_dien.hop_thoai import nhan_tieu_de_truong
    from quanlygoidien.giao_dien.man_hinh.nhap_license import o_nhieu_dong
    from quanlygoidien.giao_dien.thanh_phan import The, nut

    w = QWidget()
    w.setObjectName("capLicense")
    w.setStyleSheet(f"QWidget#capLicense {{ background: {M.NEN}; }}")
    w.setWindowTitle("Cấp license key – Sổ gọi điện")
    w.resize(780, 600)
    ngoai = QVBoxLayout(w)
    ngoai.setContentsMargins(24, 24, 24, 24)
    the = The(le=28)
    ngoai.addWidget(the)
    cot = the.noi_dung
    cot.setSpacing(10)
    ten = QLabel("Cấp license key")
    ten.setFont(phong_tieu_de(26))
    cot.addWidget(ten)
    mo_ta = QLabel("Khách mở phần mềm lần đầu sẽ thấy UUID của máy. Dán UUID đó vào đây.")
    mo_ta.setFont(phong(13.5))
    mo_ta.setStyleSheet(f"color: {M.CHU_PHU};")
    cot.addWidget(mo_ta)
    w.o_uuid, w.o_khach, w.o_key = QLineEdit(), QLineEdit(), o_nhieu_dong()
    w.o_uuid.setPlaceholderText("4C4C4544-0051-3510-8052-B4C04F4A3732")
    w.o_key.setReadOnly(True)
    w.o_key.setPlaceholderText("License key hiện ở đây")
    for nhan, o in (("UUID của máy khách", w.o_uuid), ("Tên khách hàng, để bạn tự theo dõi", w.o_khach),
                    ("License key gửi khách", w.o_key)):
        cot.addWidget(nhan_tieu_de_truong(nhan))
        cot.addWidget(o)
    w.trang_thai = QLabel()
    w.trang_thai.setFont(phong(13))
    w.trang_thai.setWordWrap(True)
    w.trang_thai.setStyleSheet(f"color: {M.CHU_PHU};")
    cot.addWidget(w.trang_thai)
    chan = QHBoxLayout()
    chan.setSpacing(8)
    b_mo = nut("Khoá bí mật và sổ cấp", "", "folder-open")
    b_mo.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(thu_muc))))
    b_chep, b_luu, w.b_tao = nut("Sao chép", "", "copy"), nut("Lưu file key", "", "download"), nut("Tạo key", "chinh", "key-round")
    chan.addWidget(b_mo)
    chan.addStretch(1)
    for b in (b_chep, b_luu, w.b_tao):
        chan.addWidget(b)
    cot.addLayout(chan)

    def xoa() -> None:
        w.o_key.clear()
        b_chep.setEnabled(False)
        b_luu.setEnabled(False)

    def tao() -> None:
        xoa()
        try:
            key = tao_key(bi_mat, w.o_uuid.text())
        except ValueError as loi:
            w.trang_thai.setText(str(loi))
            return
        w.o_key.setPlainText(key)
        b_chep.setEnabled(True)
        b_luu.setEnabled(True)
        try:
            ghi_so(thu_muc, w.o_khach.text().strip(), w.o_uuid.text(), key)
            w.trang_thai.setText("Đã tạo key và ghi vào sổ. Gửi khách dòng key trên hoặc file key.")
        except OSError:
            w.trang_thai.setText(f"Đã tạo key nhưng chưa ghi được sổ, file {FILE_SO} có thể đang mở.")

    def chep() -> None:
        QApplication.clipboard().setText(w.o_key.toPlainText())
        w.trang_thai.setText("Đã sao chép key.")

    def luu() -> None:
        file, _ = QFileDialog.getSaveFileName(w, "Lưu file key", "license.key", "License key (*.key)")
        if not file:
            return
        try:
            Path(file).write_text(w.o_key.toPlainText(), encoding="utf-8")
            w.trang_thai.setText(f"Đã lưu {file}")
        except OSError as loi:
            w.trang_thai.setText(f"Không lưu được: {loi.strerror or loi}")

    w.o_uuid.textChanged.connect(xoa)
    w.o_uuid.returnPressed.connect(tao)
    w.b_tao.clicked.connect(tao)
    b_chep.clicked.connect(chep)
    b_luu.clicked.connect(luu)
    xoa()
    return w


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ts = argparse.ArgumentParser(description="Cấp license key cho máy khách.")
    ts.add_argument("--uuid", help="UUID của máy khách")
    ts.add_argument("--khach", default="", help="tên khách hàng để ghi sổ")
    ts.add_argument("--ra", type=Path, help="file lưu key")
    t = ts.parse_args(argv)
    thu_muc = thu_muc_khoa()
    try:
        bi_mat = nap_khoa(thu_muc)
        if not t.uuid:
            from quanlygoidien.ung_dung import tao_app
            app = tao_app([sys.argv[0]])
            w = tao_cua_so(thu_muc, bi_mat)
            w.show()
            return app.exec()
        key = tao_key(bi_mat, t.uuid)
    except ValueError as loi:
        print(loi)
        return 1
    ghi_so(thu_muc, t.khach, t.uuid, key)
    if t.ra:
        t.ra.write_text(key, encoding="utf-8")
    print(key)
    return 0


if __name__ == "__main__":
    sys.exit(main())
