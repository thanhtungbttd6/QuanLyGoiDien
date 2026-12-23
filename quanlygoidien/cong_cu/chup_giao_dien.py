"""Chụp ảnh mọi màn hình vào ``anh-giao-dien/`` để xem lại giao diện (chạy được trên máy không màn hình).

    python -m quanlygoidien.cong_cu.chup_giao_dien [thư_mục_ra]
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    thu_muc_ra = Path(argv[0] if argv else "anh-giao-dien")
    thu_muc_ra.mkdir(parents=True, exist_ok=True)
    tam = tempfile.mkdtemp()
    os.environ.setdefault("QLGD_THU_MUC_DU_LIEU", tam)

    from quanlygoidien.ung_dung import tao_app
    app = tao_app([sys.argv[0]])

    from quanlygoidien.du_lieu.kho import Kho
    from quanlygoidien.giao_dien.cua_so_chinh import PHAN_HE, CuaSoChinh

    kho = Kho(Path(tam) / "chup.db")
    kho.dat_thong_tin("ten_don_vi", "Đại đội 1")
    cua_so = CuaSoChinh(kho)
    cua_so.resize(1440, 900)
    cua_so.show()
    for so, (ma, *_rest) in enumerate(PHAN_HE, start=1):
        cua_so.mo(ma)
        app.processEvents()
        cua_so.grab().save(str(thu_muc_ra / f"{so:02d}-{ma}.png"))
    # trạng thái rê chuột trên một mục điều hướng
    cua_so.mo("tong_quan")
    cua_so.nut["buoi_goi"]._re = True
    app.processEvents()
    cua_so.grab().save(str(thu_muc_ra / "00-re-chuot.png"))
    _chup_thanh_phan(thu_muc_ra / "99-thanh-phan.png")
    print(f"Đã lưu {len(PHAN_HE) + 2} ảnh vào {thu_muc_ra.resolve()}")
    kho.dong()
    return 0


def _chup_thanh_phan(duong_dan: Path) -> None:
    """Bảng mẫu thành phần: nút, ô tích, chip, ô nhập, bảng – để xem nhanh hệ màu."""
    from PySide6.QtWidgets import (
        QApplication, QCheckBox, QHBoxLayout, QLineEdit, QRadioButton, QTableWidgetItem, QVBoxLayout, QWidget,
    )

    from quanlygoidien.giao_dien.thanh_phan import Chip, nut, tao_bang

    w = QWidget()
    w.setObjectName("mau")
    w.setStyleSheet("#mau { background: #FAF9F5; }")
    w.resize(900, 400)
    cot = QVBoxLayout(w)
    cot.setContentsMargins(30, 30, 30, 30)
    hang = QHBoxLayout()
    for b in (nut("Bắt đầu gọi", "chinh", "play"), nut("Thêm người thân", "phu", "user-plus"),
              nut("Xuất Excel", "", "download"), nut("Bỏ qua", "nhe")):
        hang.addWidget(b)
    hang.addStretch(1)
    cot.addLayout(hang)
    hang = QHBoxLayout()
    o = QCheckBox("Đã gọi")
    o.setChecked(True)
    hang.addWidget(o)
    hang.addWidget(QCheckBox("Chưa gọi"))
    r = QRadioButton("Đếm ngược")
    r.setChecked(True)
    hang.addWidget(r)
    hang.addWidget(QRadioButton("Bấm giờ"))
    for chu, tong in (("Đã gọi", "xanh"), ("Đang gọi", "cam"), ("7 ngày chưa gọi", "ho_phach"), ("Hết giờ", "do")):
        hang.addWidget(Chip(chu, tong))
    hang.addStretch(1)
    cot.addLayout(hang)
    o_tim = QLineEdit()
    o_tim.setPlaceholderText("Tìm chiến sĩ…")
    cot.addWidget(o_tim)
    bang = tao_bang(["Chiến sĩ", "Gọi cho", "Thời lượng", "Kết quả"])
    for dong in (["Chiến sĩ B1-01", "Mẹ", "4:32", "Đã gọi"], ["Chiến sĩ B1-02", "Vợ", "5:00", "Đã gọi"],
                 ["Chiến sĩ B2-03", "Bố", "—", "Không nghe máy"]):
        i = bang.rowCount()
        bang.insertRow(i)
        for j, gia_tri in enumerate(dong):
            bang.setItem(i, j, QTableWidgetItem(gia_tri))
    bang.setColumnWidth(0, 220)
    bang.selectRow(1)
    cot.addWidget(bang)
    w.show()
    QApplication.processEvents()
    w.grab().save(str(duong_dan))
    w.close()


if __name__ == "__main__":
    sys.exit(main())
