"""Báo cáo: số liệu khớp màn Thống kê, file Word / Excel đọc lại được, hộp thoại xuất."""

from datetime import date, datetime

import pytest
from docx import Document
from openpyxl import load_workbook

from quanlygoidien import bao_cao
from quanlygoidien.bao_cao import noi_dung
from quanlygoidien.bao_cao.mo_hinh import TheThuc
from quanlygoidien.du_lieu import du_lieu_mau
from quanlygoidien.nghiep_vu import thong_ke_ky as tk

NAY = date(2026, 12, 27)
LUC = datetime(2026, 12, 27, 20, 30)
TT = TheThuc("Tiểu đoàn 1", "Hà Nội", "Đại đội trưởng", "Đại úy Nguyễn Văn A")


@pytest.fixture
def kho_mau(kho):
    du_lieu_mau.nap(kho, NAY)
    return kho


def test_so_lieu_khop(kho_mau):
    ky = tk.ky_buoi(kho_mau.cac_buoi_goi()[-1])
    bc = noi_dung.lap(kho_mau, ky, luc=LUC)
    s = tk.tom_tat([c for c in kho_mau.cuoc_goi_thong_ke() if ky.chua(c)], 35)
    dv = next(m.bang for m in bc.muc if m.tieu_de == "Kết quả từng đơn vị")
    assert dv.tong[2:6] == [35, s.duoc_goi, s.chua_goi, s.so_cuoc]
    assert [sum(h[i] for h in dv.hang) for i in range(2, 6)] == dv.tong[2:6]
    chua = next(m for m in bc.muc if m.tieu_de.startswith("Đồng chí chưa được gọi"))
    assert len(chua.bang.hang) == s.chua_goi > 0
    assert len(bc.so_goi.hang) == s.so_cuoc + s.khong_nghe
    assert len(bc.tung_nguoi.hang) == 35
    assert noi_dung.lap(kho_mau, ky, kem_so=False).so_goi is None


def test_theo_don_vi(kho_mau):
    cay = kho_mau.cay_don_vi()
    b1 = next(d for d in cay if d["cap"] == "trung_doi")
    a1 = next(d for d in cay if d["cha_id"] == b1["id"])
    ky = tk.ky_tuan(NAY)
    bc = noi_dung.lap(kho_mau, ky, b1["id"], luc=LUC)
    assert bc.pham_vi == f"{b1['ten']}, {bc.don_vi}" and bc.ten_file == "bao-cao-goi-dien-tuan-2026-12-21-b1"
    assert {h[3] for h in bc.so_goi.hang} <= {d["ky_hieu_day_du"] for d in cay if d["cha_id"] == b1["id"]}
    assert "Số liệu tính đến 20:30 ngày 27/12/2026." in bc.muc[0].doan
    nho = noi_dung.lap(kho_mau, ky, a1["id"], luc=LUC)      # tiểu đội: không có đơn vị con để so
    assert all(m.tieu_de != "Kết quả từng đơn vị" for m in nho.muc)


def test_so_trong(kho):
    """Chưa có quân nhân, chưa có cuộc gọi: vẫn xuất được, không lỗi chia cho 0."""
    bc = noi_dung.lap(kho, tk.ky_thang(NAY), luc=LUC)
    assert bc.so_goi is None and bc.muc[0].doan[0] == "Đơn vị chưa có chiến sĩ nào."


def test_file_word(kho_mau, tmp_path):
    bc = noi_dung.lap(kho_mau, tk.ky_buoi(kho_mau.cac_buoi_goi()[-1]), luc=LUC)
    doc = Document(bao_cao.xuat(bc, TT, tmp_path / "a.docx"))
    chu = "\n".join(p.text for p in doc.paragraphs)
    assert "BÁO CÁO" in chu and "PHỤ LỤC: SỔ GHI CUỘC GỌI" in chu
    dau = doc.tables[0].rows[0].cells
    assert "TIỂU ĐOÀN 1" in dau[0].text and "Hà Nội, ngày 27 tháng 12 năm 2026" in dau[1].text
    assert "Đại úy Nguyễn Văn A" in doc.tables[-2].rows[0].cells[1].text
    assert len(doc.tables[-1].rows) == 1 + len(bc.so_goi.hang)
    assert not list(tmp_path.glob("~*"))


def test_file_excel(kho_mau, tmp_path):
    with kho_mau.giao_dich() as kn:         # ghi chú giống công thức, có ký tự điều khiển
        kn.execute("UPDATE cuoc_goi SET ghi_chu = ? WHERE id = (SELECT MAX(id) FROM cuoc_goi)", ("=1+1\x07",))
    bc = noi_dung.lap(kho_mau, tk.ky_thang(NAY), luc=LUC)
    bao_cao.xuat(bc, TT, tmp_path / "a.docx")
    so = load_workbook(bao_cao.xuat(bc, TT, tmp_path / "a.xlsx"))
    assert so.sheetnames == ["Báo cáo", "Từng người", "Sổ ghi cuộc gọi"]
    t = so["Sổ ghi cuộc gọi"]
    assert t.max_row == 1 + len(bc.so_goi.hang)
    assert isinstance(t["B2"].value, datetime) and str(t["G2"].value).startswith("0")
    assert sum(h[9].value == "=1+1" for h in t.iter_rows(min_row=2)) == 1
    assert _khong_cong_thuc(tmp_path / "a.xlsx")


def _khong_cong_thuc(tep) -> bool:
    """openpyxl đọc lại chữ bắt đầu bằng "=" thành công thức, nên xem thẳng trong file: không có thẻ <f>."""
    import zipfile
    with zipfile.ZipFile(tep) as z:
        return not any(b"<f>" in z.read(n) for n in z.namelist() if n.startswith("xl/worksheets/sheet"))


def test_file_dang_mo(kho_mau, tmp_path, monkeypatch):
    bc = noi_dung.lap(kho_mau, tk.ky_tuan(NAY), luc=LUC)
    cu = tmp_path / "a.docx"
    cu.write_text("bản cũ", encoding="utf-8")

    def khoa(*_a):
        raise PermissionError
    monkeypatch.setattr("pathlib.Path.replace", khoa)
    with pytest.raises(ValueError, match="đang mở"):
        bao_cao.xuat(bc, TT, cu)
    assert cu.read_text(encoding="utf-8") == "bản cũ" and [p.name for p in tmp_path.glob("*.docx")] == ["a.docx"]


def test_hop_thoai(kho_mau, tmp_path, monkeypatch):
    from quanlygoidien.ung_dung import tao_app
    tao_app(["kiem-thu"])
    from quanlygoidien.giao_dien.man_hinh import xuat_bao_cao as m
    mo = []
    monkeypatch.setattr(m, "mo_tep", lambda p: mo.append(p) or True)
    ky = tk.ky_buoi(kho_mau.cac_buoi_goi()[-1])
    hop = m.HopThoaiXuatBaoCao(None, kho_mau, ky)
    hop.o["cap_tren"].setText("Tiểu đoàn 1")
    hop.o_kem.setChecked(False)
    dich = tmp_path / "bc.xlsx"
    monkeypatch.setattr(m.QFileDialog, "getSaveFileName", lambda *_a: (str(dich.with_suffix("")), ""))
    hop.nut_excel.click()
    assert mo == [dich] and load_workbook(dich).sheetnames == ["Báo cáo", "Từng người"]
    lan_sau = m.HopThoaiXuatBaoCao(None, kho_mau, ky)
    assert lan_sau.o["cap_tren"].text() == "Tiểu đoàn 1" and not lan_sau.o_kem.isChecked()


def test_tao_buoi_dung_thoi_gian_trong_cai_dat(kho):
    from quanlygoidien.ung_dung import tao_app
    tao_app(["kiem-thu"])
    from quanlygoidien.giao_dien.man_hinh.buoi_goi import HopThoaiBuoiGoi
    kho.dat_thong_tin("phut_moi_cuoc", "8")
    hop = HopThoaiBuoiGoi(None, kho)
    hop.luu()
    assert kho.lay_buoi_goi(hop.buoi_id)["thoi_luong_cho_phep"] == 8 * 60
    kho.dat_thong_tin("phut_moi_cuoc", "3")                 # đổi Cài đặt không ảnh hưởng buổi đã tạo
    sua = HopThoaiBuoiGoi(None, kho, kho.lay_buoi_goi(hop.buoi_id))
    sua.luu()
    assert kho.lay_buoi_goi(hop.buoi_id)["thoi_luong_cho_phep"] == 8 * 60
    sua = HopThoaiBuoiGoi(None, kho, kho.lay_buoi_goi(hop.buoi_id))
    sua.o_toan.setValue(5)                                  # buổi ngắn hơn một cuộc: rút theo buổi
    sua.luu()
    assert kho.lay_buoi_goi(hop.buoi_id)["thoi_luong_cho_phep"] == 5 * 60
