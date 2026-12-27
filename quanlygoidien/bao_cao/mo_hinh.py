"""Mô hình báo cáo dùng chung cho bộ ghi Word và Excel."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime

from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_thoi_luong

_KY_TU_CAM = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")    # Word, Excel không nhận


def chu_sach(chu: object) -> str:
    return _KY_TU_CAM.sub("", str(chu if chu is not None else ""))


class ThoiLuong(int):
    """Số giây của cuộc gọi. Word in ``5:10``; Excel ghi thành số để tính tiếp được."""


@dataclass
class Cot:
    ten: str
    rong: float             # bề rộng tương đối (Word) = số ký tự (Excel)
    giua: bool = True       # False: căn trái (họ tên, ghi chú)


@dataclass
class Bang:
    cot: list[Cot]
    hang: list[list]                    # ô: str | int | ThoiLuong | datetime | None
    tong: list | None = None            # dòng cộng in đậm


@dataclass
class Muc:
    tieu_de: str
    doan: list[str] = field(default_factory=list)
    bang: Bang | None = None


@dataclass
class TheThuc:
    """Phần thể thức cán bộ tự điền; để trống thì chừa chỗ ghi tay."""

    cap_tren: str = ""
    dia_danh: str = ""
    chuc_vu_ky: str = "Đại đội trưởng"
    nguoi_ky: str = ""


@dataclass
class BaoCao:
    ky: str                     # "Tuần 21/12 – 27/12/2026"
    pham_vi: str                # "Đại đội 1" hoặc "Trung đội 1, Đại đội 1"
    don_vi: str                 # tên đại đội (đầu văn bản)
    lap_luc: datetime
    ten_file: str               # tên gợi ý, chưa có đuôi
    tom_tat: str                # một câu cho hộp thoại xuất
    muc: list[Muc]              # phần báo cáo chính
    tung_nguoi: Bang            # chỉ Excel
    so_goi: Bang | None         # phụ lục: sổ ghi từng cuộc

    TEN = "Kết quả tổ chức cho chiến sĩ gọi điện về gia đình"

    @property
    def ngay_lap(self) -> date:
        return self.lap_luc.date()

    def dong_ngay(self, tt: TheThuc) -> str:
        n = self.ngay_lap
        return f"{tt.dia_danh.strip() or '……………'}, ngày {n:%d} tháng {n:%m} năm {n.year}"

    def noi_nhan(self, tt: TheThuc) -> list[str]:
        return ([f"- {tt.cap_tren.strip()};"] if tt.cap_tren.strip() else []) + ["- Lưu: đơn vị."]


def chu_o(gia_tri: object) -> str:
    """Giá trị ô → chữ in trên giấy."""
    if gia_tri is None:
        return ""
    if isinstance(gia_tri, ThoiLuong):
        return dinh_dang_thoi_luong(gia_tri)
    if isinstance(gia_tri, datetime):
        return f"{gia_tri:%H:%M  %d/%m/%Y}"
    return chu_sach(gia_tri)
