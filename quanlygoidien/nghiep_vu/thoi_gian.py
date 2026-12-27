"""Tiện ích ngày giờ: định dạng thời lượng, kỳ tuần / tháng.

Quy ước lưu trữ: ngày ``YYYY-MM-DD``, thời điểm ``YYYY-MM-DDTHH:MM:SS`` (giờ máy), thời lượng tính bằng giây.
Tuần bắt đầu từ Thứ Hai.
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta

THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]


def dinh_dang_thoi_luong(giay: int | float | None) -> str:
    """125 → ``2:05``; 3725 → ``1:02:05``; None → ``—``."""
    if giay is None:
        return "—"
    giay = max(0, int(round(giay)))
    gio, du = divmod(giay, 3600)
    phut, giay = divmod(du, 60)
    return f"{gio}:{phut:02d}:{giay:02d}" if gio else f"{phut}:{giay:02d}"


def dinh_dang_thoi_luong_chu(giay: int | float | None) -> str:
    """Dạng đọc cho báo cáo: 125 → ``2 phút 5 giây``; 3600 → ``1 giờ``."""
    if not giay:
        return "0 phút"
    giay = int(round(giay))
    gio, du = divmod(giay, 3600)
    phut, giay = divmod(du, 60)
    phan = []
    if gio:
        phan.append(f"{gio} giờ")
    if phut:
        phan.append(f"{phut} phút")
    if giay and not gio:
        phan.append(f"{giay} giây")
    return " ".join(phan) or "0 phút"


def dinh_dang_phut(giay: int | float | None) -> str:
    """Số phút bình quân: 455 → ``7,6 phút``; 600 → ``10 phút``."""
    return f"{(giay or 0) / 60:.1f}".replace(".", ",").removesuffix(",0") + " phút"


def so_giay_giua(bat_dau: str | datetime, ket_thuc: str | datetime) -> int:
    if isinstance(bat_dau, str):
        bat_dau = datetime.fromisoformat(bat_dau)
    if isinstance(ket_thuc, str):
        ket_thuc = datetime.fromisoformat(ket_thuc)
    return max(0, int((ket_thuc - bat_dau).total_seconds()))


def tuan_chua(ngay: date) -> tuple[date, date]:
    """(Thứ Hai, Chủ nhật) của tuần chứa ``ngay``."""
    dau = ngay - timedelta(days=ngay.weekday())
    return dau, dau + timedelta(days=6)


def thang_chua(ngay: date) -> tuple[date, date]:
    cuoi = calendar.monthrange(ngay.year, ngay.month)[1]
    return ngay.replace(day=1), ngay.replace(day=cuoi)


def dinh_dang_ngay(ngay: date, co_thu: bool = True) -> str:
    """``Thứ Hai, 21/12/2026`` hoặc ``21/12/2026``."""
    chu = ngay.strftime("%d/%m/%Y")
    return f"{THU[ngay.weekday()]}, {chu}" if co_thu else chu


def so_ngay_tu(moc: date | str | None, hom_nay: date) -> int | None:
    """Số ngày từ ``moc`` đến ``hom_nay`` (None nếu chưa có mốc) – dùng cho "bao lâu chưa gọi"."""
    if moc is None:
        return None
    if isinstance(moc, str):
        moc = date.fromisoformat(moc[:10])
    return (hom_nay - moc).days


def cach_day(so_ngay: int | None) -> str:
    """Chữ cho số ngày từ lần gọi gần nhất."""
    return ("Chưa gọi lần nào" if so_ngay is None else "Hôm nay" if so_ngay <= 0 else "Hôm qua" if so_ngay == 1
            else f"{so_ngay} ngày trước")
