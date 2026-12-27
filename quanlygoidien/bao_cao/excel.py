"""Ghi báo cáo ra Excel: trang "Báo cáo" để in, trang "Từng người" và "Sổ ghi cuộc gọi" để lọc, sắp xếp, tính tiếp."""

from __future__ import annotations

import math
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from quanlygoidien.bao_cao.mo_hinh import Bang, BaoCao, TheThuc, ThoiLuong, chu_sach

_CANH = Side(style="thin", color="8A8A8A")
_VIEN = Border(left=_CANH, right=_CANH, top=_CANH, bottom=_CANH)
_NEN = PatternFill("solid", fgColor="E7F0EA")
SO_COT = 7                                  # trang Báo cáo: các bảng dùng chung lưới cột này
RONG = [6, 28, 12, 12, 12, 12, 18]


def _phong(co: float = 13, dam=False, nghieng=False) -> Font:
    return Font(name="Times New Roman", size=co, bold=dam, italic=nghieng)


def _ghi_o(o, gia_tri, giua=True, dam=False, co: float = 12) -> None:
    if isinstance(gia_tri, ThoiLuong):
        o.value, o.number_format = gia_tri / 86400, "[m]:ss"
    elif isinstance(gia_tri, datetime):
        o.value, o.number_format = gia_tri, "dd/mm/yyyy hh:mm"
    elif isinstance(gia_tri, str):
        o.value = chu_sach(gia_tri)
        if o.data_type == "f":              # ghi chú bắt đầu bằng "=" vẫn là chữ, không thành công thức
            o.data_type = "s"
    else:
        o.value = gia_tri
    o.font = _phong(co, dam)
    o.alignment = Alignment(horizontal="center" if giua else "left", vertical="center", wrap_text=True)
    o.border = _VIEN


def _in(ws, ngang: bool, lap: str | None = None) -> None:
    ws.page_setup.orientation = "landscape" if ngang else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.page_margins.left, ws.page_margins.right = 0.7, 0.5
    ws.print_options.horizontalCentered = True
    ws.oddFooter.center.text = "&P/&N"
    if lap:
        ws.print_title_rows = lap


def _so_dong(chu: str, rong: float) -> int:
    return max(1, math.ceil(len(chu) * 1.15 / rong))


def _bang(ws, b: Bang, dong: int, nhip: list[tuple[int, int]] | None = None) -> int:
    """Ghi bảng từ hàng ``dong``; ``nhip``: mỗi cột của bảng chiếm (cột đầu, cột cuối) nào. Trả hàng kế tiếp."""
    nhip = nhip or [(i, i) for i in range(1, len(b.cot) + 1)]
    for i, hang in enumerate([[c.ten for c in b.cot], *b.hang, *([b.tong] if b.tong else [])]):
        dam = i == 0 or (b.tong is not None and i == len(b.hang) + 1)
        cao = 1
        for c, gia_tri, (dau, cuoi) in zip(b.cot, hang, nhip):
            _ghi_o(ws.cell(dong, dau), gia_tri, c.giua or i == 0, dam)
            for k in range(dau, cuoi + 1):
                ws.cell(dong, k).border = _VIEN
                if i == 0:
                    ws.cell(dong, k).fill = _NEN
            if cuoi > dau:
                ws.merge_cells(start_row=dong, end_row=dong, start_column=dau, end_column=cuoi)
            if isinstance(gia_tri, str):
                cao = max(cao, _so_dong(gia_tri, c.rong))
        ws.row_dimensions[dong].height = 17 * cao + 3
        dong += 1
    return dong


def _trang_bao_cao(ws, bc: BaoCao, tt: TheThuc) -> None:
    for i, r in enumerate(RONG, 1):
        ws.column_dimensions[get_column_letter(i)].width = r
    dong = 1

    def gop(dau: int, cuoi: int, chu: str, font: Font, can="center") -> None:
        ws.merge_cells(start_row=dong, end_row=dong, start_column=dau, end_column=cuoi)
        o = ws.cell(dong, dau)
        _ghi_o(o, chu)
        o.font, o.border = font, Border()
        o.alignment = Alignment(horizontal=can, vertical="center", wrap_text=True)

    cap_tren = tt.cap_tren.strip().upper()
    dau = [(cap_tren, _phong(12)), (bc.don_vi.upper(), _phong(12, True))]
    dau = (dau if cap_tren else dau[1:] + [("", _phong(12))]) + [("", _phong(12))]
    for (trai, f1), (phai, f2) in zip(dau, (("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", _phong(12, True)),
                                            ("Độc lập - Tự do - Hạnh phúc", _phong(13, True)),
                                            (bc.dong_ngay(tt), _phong(13, nghieng=True)))):
        gop(1, 2, trai, f1)
        gop(3, SO_COT, phai, f2)
        ws.row_dimensions[dong].height = 19
        dong += 1
    dong += 1
    for chu in ("BÁO CÁO", bc.TEN, bc.ky):
        gop(1, SO_COT, chu, _phong(14, True))
        ws.row_dimensions[dong].height = 20
        dong += 1
    dong += 1
    if bc.pham_vi != bc.don_vi:
        gop(1, SO_COT, f"Đơn vị: {bc.pham_vi}.", _phong(), "left")
        dong += 1
    for i, m in enumerate(bc.muc, 1):
        gop(1, SO_COT, f"{i}. {m.tieu_de}", _phong(13, True), "left")
        ws.row_dimensions[dong].height = 22
        dong += 1
        for d in m.doan:
            gop(1, SO_COT, d, _phong(), "left")
            ws.row_dimensions[dong].height = 18 * _so_dong(d, sum(RONG)) + 2
            dong += 1
        if m.bang:
            # bảng ít cột hơn lưới: cột "Lần gọi gần nhất" chiếm hai cột
            thua = SO_COT - len(m.bang.cot)
            nhip, k = [], 1
            for j in range(len(m.bang.cot)):
                them = thua if j == len(m.bang.cot) - 2 else 0
                nhip.append((k, k + them))
                k += 1 + them
            dong = _bang(ws, m.bang, dong, nhip)
        dong += 1
    dau_ky = dong
    gop(4, SO_COT, tt.chuc_vu_ky.strip().upper(), _phong(13, True))
    gop(1, 2, "Nơi nhận:", _phong(12, True, True), "left")
    for d in bc.noi_nhan(tt):
        dong += 1
        gop(1, 2, d, _phong(11), "left")
    dong = max(dong + 1, dau_ky + 4)
    gop(4, SO_COT, tt.nguoi_ky.strip(), _phong(13, True))
    ws.sheet_view.showGridLines = False
    _in(ws, False)


def _trang_bang(ws, b: Bang) -> None:
    """Bảng thuần từ ô A1: lọc, sắp xếp được ngay."""
    for i, c in enumerate(b.cot, 1):
        ws.column_dimensions[get_column_letter(i)].width = c.rong + 2      # chừa chỗ cho nút lọc
    cuoi = _bang(ws, b, 1) - 1
    ws.auto_filter.ref = f"A1:{get_column_letter(len(b.cot))}{max(cuoi, 1)}"
    ws.freeze_panes = "A2"
    _in(ws, True, "1:1")


def ghi(bc: BaoCao, tt: TheThuc, duong_dan: Path) -> None:
    so = Workbook()
    so.properties.creator, so.properties.title = chu_sach(bc.don_vi), f"{bc.TEN}. {bc.ky}"
    trang = so.active
    trang.title = "Báo cáo"
    _trang_bao_cao(trang, bc, tt)
    _trang_bang(so.create_sheet("Từng người"), bc.tung_nguoi)
    if bc.so_goi:
        _trang_bang(so.create_sheet("Sổ ghi cuộc gọi"), bc.so_goi)
    so.save(duong_dan)
