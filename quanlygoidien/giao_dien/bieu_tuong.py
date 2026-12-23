"""Biểu tượng Lucide (ISC) nhúng trong ``tai_nguyen/bieu_tuong``, tô màu lúc chạy.

``icon("phone-call", Mau.CAM)`` → ``QIcon``. SVG gốc dùng ``stroke="currentColor"`` nên đổi màu bằng thay chuỗi.
Thêm biểu tượng: chép file SVG từ gói npm ``lucide-static`` (thư mục ``icons/``), bỏ dòng chú thích giấy phép.
"""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from quanlygoidien.cau_hinh import thu_muc_tai_nguyen


@lru_cache(maxsize=None)
def _svg(ten: str) -> str:
    return (thu_muc_tai_nguyen() / "bieu_tuong" / f"{ten}.svg").read_text(encoding="utf-8")


def anh(ten: str, mau: str, co: int = 20, net: float = 1.8, ti_le: float = 2.0) -> QPixmap:
    """Ảnh biểu tượng ``co`` px (vẽ ở độ phân giải ``ti_le`` lần cho nét mịn trên màn hình HiDPI)."""
    noi_dung = _svg(ten).replace("currentColor", mau).replace('stroke-width="2"', f'stroke-width="{net}"')
    ve = QSvgRenderer(QByteArray(noi_dung.encode("utf-8")))
    canh = round(co * ti_le)
    pm = QPixmap(canh, canh)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    ve.render(p, QRectF(0, 0, canh, canh))
    p.end()
    pm.setDevicePixelRatio(ti_le)
    return pm


def icon(ten: str, mau: str, co: int = 20, mau_re: str | None = None) -> QIcon:
    """``mau_re``: màu khi rê chuột (chế độ Active của QIcon)."""
    ic = QIcon(anh(ten, mau, co))
    if mau_re:
        ic.addPixmap(anh(ten, mau_re, co), QIcon.Mode.Active)
    return ic
