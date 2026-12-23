"""Chụp ảnh mọi màn hình (dữ liệu mẫu) vào ``anh-giao-dien/`` để xem lại giao diện; chạy được trên máy không màn hình.

    python -m quanlygoidien.cong_cu.chup_giao_dien [thư_mục_ra]
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path


def _cho(ms: int) -> None:
    """Chờ cho hoạt ảnh chạy xong."""
    from PySide6.QtWidgets import QApplication
    het = time.monotonic() + ms / 1000
    while time.monotonic() < het:
        QApplication.processEvents()
        time.sleep(0.01)


def _chup_kem_hop_thoai(cua_so, hop, duong_dan: Path) -> None:
    """Ảnh cửa sổ có lớp phủ + hộp thoại đặt giữa (hộp thoại là cửa sổ riêng nên ghép tay)."""
    from PySide6.QtGui import QPainter
    hop.show()
    _cho(350)
    nen = cua_so.grab()
    anh_hop = hop.grab()
    p = QPainter(nen)
    p.drawPixmap((nen.width() - anh_hop.width()) // 2, (nen.height() - anh_hop.height()) // 2, anh_hop)
    p.end()
    nen.save(str(duong_dan))
    hop.reject()
    _cho(50)


def _tao_file_excel_mau(duong_dan: Path) -> None:
    """File "lộn xộn" như cán bộ hay có: tiêu đề ở dòng 3, cột đảo, viết tắt, thiếu số 0, có dòng trùng / lỗi."""
    from openpyxl import Workbook
    so = Workbook()
    t = so.active
    t.title = "DS b2"
    t["A1"] = "DANH SÁCH QUÂN NHÂN TRUNG ĐỘI 2"
    t.append([])
    t.append(["TT", "Họ tên", "CB", "CV", "Đơn vị", "SĐT mẹ", "SĐT bố", "Quê"])
    t.append([1, "trần  văn hùng", "B2", "cs", "a1 b2", 912345671, "0987 654 321", "Nam Định"])
    t.append([2, "Lê Quang Huy", "Binh nhất", "cs", "a2/b2", "0912.345.672", None, "Hà Nam"])
    t.append([3, "Phạm Đức Long", "h2", "at", "a3 b2", "0912345673", None, "Thái Bình"])
    t.append([4, "Đỗ Minh Khang", "B1", "cs", "b9", "0912345674", None, "Ninh Bình"])
    t.append([5, "Lê Quang Huy", "B2", "cs", "a2 b2", "0912345675", None, "Hà Nam"])
    t.append([6, "Vũ Tiến Đạt", "Tân binh", "cs", "a1", "12345", None, "Hải Dương"])
    so.save(duong_dan)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QLGD_TAT_AM_THANH"] = "1"
    thu_muc_ra = Path(argv[0] if argv else "anh-giao-dien")
    thu_muc_ra.mkdir(parents=True, exist_ok=True)
    tam = Path(tempfile.mkdtemp())
    os.environ.setdefault("QLGD_THU_MUC_DU_LIEU", str(tam))

    from quanlygoidien.ung_dung import tao_app
    tao_app([sys.argv[0]])

    from quanlygoidien.du_lieu import du_lieu_mau
    from quanlygoidien.du_lieu.kho import Kho
    from quanlygoidien.giao_dien import hieu_ung
    from quanlygoidien.giao_dien.cua_so_chinh import PHAN_HE, CuaSoChinh
    from quanlygoidien.giao_dien.hop_thoai import HopThoai, _hop_thoai_chu
    from quanlygoidien.giao_dien.man_hinh.hop_thoai_quan_nhan import HopThoaiQuanNhan
    from quanlygoidien.giao_dien.man_hinh.nhap_excel import HopThoaiNhapExcel
    from quanlygoidien.giao_dien.thanh_phan import nut

    kho = Kho(tam / "chup.db")
    du_lieu_mau.nap(kho)
    cua_so = CuaSoChinh(kho)
    cua_so.resize(1440, 900)
    cua_so.show()
    _cho(1400)
    cua_so.grab().save(str(thu_muc_ra / "00-chao.png"))
    cua_so.vao_phan_mem()
    _cho(500)
    for so, (ma, *_rest) in enumerate(PHAN_HE, start=1):
        cua_so.mo(ma)
        _cho(900)
        cua_so.grab().save(str(thu_muc_ra / f"{so:02d}-{ma}.png"))

    qn = cua_so.man_hinh["quan_nhan"]
    cua_so.mo("quan_nhan")
    _cho(600)
    hieu_ung.thong_bao(qn, "thanh_cong", "Đã nhập 4 quân nhân", "Bỏ qua 2 dòng trùng hoặc lỗi.", am=False)
    _cho(500)
    cua_so.grab().save(str(thu_muc_ra / "20-thong-bao.png"))
    _chup_kem_hop_thoai(cua_so, HopThoaiQuanNhan(qn, kho, qn._ds[12]["id"]), thu_muc_ra / "21-ho-so.png")
    hop = _hop_thoai_chu(qn, "Xoá hồ sơ Nguyễn Văn An?", "Hồ sơ và 2 số người thân sẽ bị xoá khỏi sổ. "
                         "Không hoàn tác được.", "triangle-alert", "do")
    hop.them_nut(nut("Huỷ", "nhe"))
    hop.them_nut(nut("Xoá hồ sơ", "nguy_hiem"))
    _chup_kem_hop_thoai(cua_so, hop, thu_muc_ra / "22-xac-nhan.png")
    tep = tam / "ds-b2.xlsx"
    _tao_file_excel_mau(tep)
    _chup_kem_hop_thoai(cua_so, HopThoaiNhapExcel(qn, kho, tep), thu_muc_ra / "23-nhap-excel.png")
    assert isinstance(hop, HopThoai)
    print(f"Đã lưu ảnh vào {thu_muc_ra.resolve()}")
    kho.dong()
    return 0


if __name__ == "__main__":
    sys.exit(main())
