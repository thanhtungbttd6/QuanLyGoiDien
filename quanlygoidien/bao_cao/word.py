"""Ghi báo cáo ra Word: khổ A4, Times New Roman 14, thể thức văn bản hành chính; phụ lục sổ ghi cuộc gọi ở trang ngang."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from quanlygoidien.bao_cao.mo_hinh import Bang, BaoCao, TheThuc, chu_o, chu_sach

PHONG = "Times New Roman"
CO = 14
NEN_TIEU_DE = "E7F0EA"
GIUA, TRAI, DEU = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.JUSTIFY


def _the(ten: str, **thuoc_tinh: str):
    e = OxmlElement(ten)
    for k, v in thuoc_tinh.items():
        e.set(qn(f"w:{k}"), v)
    return e


def _doan(cho, chu: str = "", co: float = CO, dam=False, nghieng=False, can=GIUA, truoc=0.0, sau=0.0, thut=0.0,
          dau_tien=False, giu=False):
    """Thêm đoạn vào tài liệu / ô bảng. ``dau_tien``: dùng đoạn trống có sẵn của ô; ``giu``: không rời đoạn sau."""
    p = cho.paragraphs[0] if dau_tien else cho.add_paragraph()
    p.alignment = can
    f = p.paragraph_format
    f.space_before, f.space_after, f.line_spacing, f.keep_with_next = Pt(truoc), Pt(sau), 1.08, giu
    if thut:
        f.first_line_indent = Cm(thut)
    r = p.add_run(chu_sach(chu))
    r.font.size, r.bold, r.italic = Pt(co), dam, nghieng
    return p


def _khung(doc, rong_cm: list[float], vien: bool, so_hang: int = 1):
    t = doc.add_table(rows=so_hang, cols=len(rong_cm))
    if vien:
        t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    if vien:                    # lề trong ô hẹp để số điện thoại, ngày giờ nằm trên một dòng
        le = _the("w:tblCellMar")
        for canh in ("left", "right"):
            le.append(_the(f"w:{canh}", w="60", type="dxa"))
        t._tbl.tblPr.append(le)
    for cot, w in zip(t.columns, rong_cm):
        cot.width = Cm(w)
        for o in cot.cells:
            o.width = Cm(w)
    return t


def _bang(doc, b: Bang, rong: float, co: float, lien_sau=False) -> None:
    """``lien_sau``: hai hàng cuối đi cùng khối ký, để chữ ký không nằm trơ trọi một trang."""
    tong_rong = sum(c.rong for c in b.cot)
    hang = b.hang + ([b.tong] if b.tong else [])
    t = _khung(doc, [rong * c.rong / tong_rong for c in b.cot], True, 1 + len(hang))
    cac_hang = list(t.rows)
    for tr in cac_hang:
        tr._tr.get_or_add_trPr().append(_the("w:cantSplit"))
    cac_hang[0]._tr.get_or_add_trPr().append(_the("w:tblHeader"))       # lặp lại khi sang trang
    for i, tr in enumerate(cac_hang):
        dong = [c.ten for c in b.cot] if i == 0 else hang[i - 1]
        dam = i == 0 or (b.tong is not None and i == len(hang))
        for c, o, gia_tri in zip(b.cot, tr.cells, dong):
            o.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            _doan(o, chu_o(gia_tri), co, dam, can=GIUA if c.giua or i == 0 else TRAI, truoc=2, sau=2, dau_tien=True,
                  giu=i == 0 or (lien_sau and i >= len(cac_hang) - 2))
            if i == 0:
                o._tc.get_or_add_tcPr().append(_the("w:shd", val="clear", color="auto", fill=NEN_TIEU_DE))


def _phan_dau(doc, bc: BaoCao, tt: TheThuc, rong: float) -> None:
    trai, phai = _khung(doc, [rong * 0.38, rong * 0.62], False).rows[0].cells
    if tt.cap_tren.strip():
        _doan(trai, tt.cap_tren.strip().upper(), 13, dau_tien=True)
    _doan(trai, bc.don_vi.upper(), 13, True, dau_tien=not tt.cap_tren.strip())
    _doan(trai, "–––––––", 9, True)
    _doan(phai, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", 12, True, dau_tien=True)
    _doan(phai, "Độc lập - Tự do - Hạnh phúc", 13, True)
    _doan(phai, "–––––––––––––––––––––", 9, True)
    _doan(phai, bc.dong_ngay(tt), 13, nghieng=True, truoc=2)
    _doan(doc, "BÁO CÁO", CO, True, truoc=16)
    _doan(doc, bc.TEN, CO, True)
    _doan(doc, bc.ky, CO, True)
    _doan(doc, "–––––––––", 9, True, sau=6)


def _ky_ten(doc, bc: BaoCao, tt: TheThuc, rong: float) -> None:
    _doan(doc, "", 6, giu=True)
    t = _khung(doc, [rong * 0.45, rong * 0.55], False)
    t.rows[0]._tr.get_or_add_trPr().append(_the("w:cantSplit"))         # khối ký không bị tách sang trang sau
    trai, phai = t.rows[0].cells
    _doan(trai, "Nơi nhận:", 12, True, True, TRAI, dau_tien=True)
    for d in bc.noi_nhan(tt):
        _doan(trai, d, 11, can=TRAI)
    _doan(phai, tt.chuc_vu_ky.strip().upper(), CO, True, dau_tien=True)
    for _ in range(3):
        _doan(phai)
    _doan(phai, tt.nguoi_ky.strip(), CO, True)


def _so_trang(sec) -> None:
    """Số trang ở giữa lề trên, trang đầu không ghi."""
    sec.different_first_page_header_footer = True
    p = sec.header.paragraphs[0]
    p.alignment = GIUA
    r = p.add_run()
    for e in (_the("w:fldChar", fldCharType="begin"), _the("w:instrText"), _the("w:fldChar", fldCharType="end")):
        if e.tag == qn("w:instrText"):
            e.text = "PAGE"
        r._r.append(e)


def ghi(bc: BaoCao, tt: TheThuc, duong_dan: Path) -> None:
    doc = Document()
    kieu = doc.styles["Normal"]
    kieu.font.name, kieu.font.size = PHONG, Pt(CO)
    kieu.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), PHONG)
    thong_tin = doc.core_properties
    thong_tin.author, thong_tin.title, thong_tin.comments = chu_sach(bc.don_vi), f"{bc.TEN}. {bc.ky}", ""
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(1.5), Cm(2), Cm(2)
    _so_trang(sec)
    rong = 16.5
    _phan_dau(doc, bc, tt, rong)
    if bc.pham_vi != bc.don_vi:
        _doan(doc, f"Đơn vị: {bc.pham_vi}.", can=DEU, truoc=4, thut=1)
    for i, m in enumerate(bc.muc, 1):
        _doan(doc, f"{i}. {m.tieu_de}", dam=True, can=TRAI, truoc=10, sau=4, thut=1, giu=True)
        cuoi = i == len(bc.muc)
        for d in m.doan:
            _doan(doc, d, can=DEU, sau=3, thut=1, giu=cuoi and d is m.doan[-1])
        if m.bang:
            _bang(doc, m.bang, rong, 13, cuoi)
    _ky_ten(doc, bc, tt, rong)
    if bc.so_goi:
        sec = doc.add_section(WD_SECTION.NEW_PAGE)
        sec.different_first_page_header_footer = False      # phụ lục luôn sang trang mới, có số trang
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21)
        sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(2), Cm(1.5), Cm(2), Cm(1.5)
        _doan(doc, "PHỤ LỤC: SỔ GHI CUỘC GỌI", CO, True, giu=True)
        _doan(doc, f"{bc.ky}. {bc.pham_vi}", 13, nghieng=True, sau=6, giu=True)
        _bang(doc, bc.so_goi, 26.2, 11)
    doc.save(str(duong_dan))
