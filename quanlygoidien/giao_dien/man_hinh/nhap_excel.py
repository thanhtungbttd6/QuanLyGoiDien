"""Hộp thoại nhập danh sách quân nhân từ Excel: đọc → xem trước từng dòng (hợp lệ / lưu ý / bỏ qua / lỗi) → nhập."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QTableWidgetItem

from quanlygoidien.du_lieu.excel import doc_bang_tinh
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.giao_dien import am_thanh
from quanlygoidien.giao_dien.chu_de import M, phong
from quanlygoidien.giao_dien.hop_thoai import HopThoai, hoi_xac_nhan, nhan_tieu_de_truong
from quanlygoidien.giao_dien.man_hinh.co_so import do_combo_don_vi
from quanlygoidien.giao_dien.thanh_phan import Chip, nut, tao_bang
from quanlygoidien.nghiep_vu import nhap_lieu, so_dien_thoai
from quanlygoidien.nghiep_vu.danh_muc import KY_HIEU_CAP_BAC, QUAN_HE

_TONG = {nhap_lieu.HOP_LE: "xanh", nhap_lieu.CANH_BAO: "ho_phach", nhap_lieu.BO_QUA: "xam", nhap_lieu.LOI: "do"}


class HopThoaiNhapExcel(HopThoai):
    def __init__(self, cha, kho: Kho, duong_dan: Path, don_vi_mac_dinh: int | None = None):
        super().__init__(cha, "Nhập danh sách từ Excel", "file-spreadsheet", "xanh", rong=1040)
        self.kho, self.duong_dan = kho, Path(duong_dan)
        self.so_da_nhap = 0
        self.cac_trang = doc_bang_tinh(self.duong_dan)  # ValueError → nơi gọi báo lỗi

        hang = QHBoxLayout()
        hang.setSpacing(12)
        self.nhan_tep = QLabel()
        self.nhan_tep.setWordWrap(True)
        self.nhan_tep.setFont(phong(13))
        self.nhan_tep.setStyleSheet(f"color: {M.CHU_PHU}; border: none;")
        hang.addWidget(self.nhan_tep, 1)
        hang.addWidget(nhan_tieu_de_truong("Đơn vị nhận (khi dòng không ghi đơn vị)"))
        self.o_don_vi = QComboBox()
        do_combo_don_vi(self.o_don_vi, kho, "— Theo cột Đơn vị trong file —", don_vi_mac_dinh)
        self.o_don_vi.setMinimumWidth(240)
        self.o_don_vi.currentIndexChanged.connect(self.phan_tich)
        hang.addWidget(self.o_don_vi)
        self.than.addLayout(hang)

        self.hang_tong = QHBoxLayout()
        self.hang_tong.setSpacing(8)
        self.than.addLayout(self.hang_tong)
        self.loi_chung = QLabel()
        self.loi_chung.setWordWrap(True)
        self.loi_chung.setFont(phong(13, QFont.Weight.Medium))
        self.loi_chung.setStyleSheet(f"background: {M.DO_NHAT}; color: {M.DO}; border-radius: 8px; padding: 10px 12px;")
        self.than.addWidget(self.loi_chung)

        self.bang = tao_bang(["Dòng", "Tình trạng", "Họ tên", "CB", "CV", "ĐV", "Người thân", "Ghi chú"], cot_gian=7)
        self.bang.verticalHeader().setDefaultSectionSize(36)
        for i, rong in enumerate((56, 112, 200, 56, 64, 80, 190)):
            self.bang.setColumnWidth(i, rong)
        self.bang.setMinimumHeight(380)
        self.than.addWidget(self.bang)

        self.them_nut(nut("Huỷ", "nhe")).clicked.connect(self.reject)
        self.nut_nhap = self.them_nut(nut("Nhập", "chinh", "upload"))
        self.nut_nhap.clicked.connect(self.nhap)
        self.phan_tich()

    def phan_tich(self) -> None:
        self.kq = nhap_lieu.phan_tich(self.cac_trang, self.kho.tra_don_vi, self.o_don_vi.currentData(),
                                      self.kho.khoa_ho_ten_da_co())
        kq = self.kq
        if kq.cot:
            self.nhan_tep.setText(f"<b>{self.duong_dan.name}</b> · trang \"{kq.ten_trang}\", tiêu đề ở dòng "
                                  f"{kq.dong_tieu_de}. Nhận các cột: {kq.mo_ta_cot()}.")
        else:
            self.nhan_tep.setText(f"<b>{self.duong_dan.name}</b>")
        self.loi_chung.setText("\n".join(kq.loi_chung))
        self.loi_chung.setVisible(bool(kq.loi_chung))

        while self.hang_tong.count():
            w = self.hang_tong.takeAt(0).widget()
            if w:
                w.deleteLater()
        dem = kq.dem()
        for tt in (nhap_lieu.HOP_LE, nhap_lieu.CANH_BAO, nhap_lieu.BO_QUA, nhap_lieu.LOI):
            if dem[tt]:
                self.hang_tong.addWidget(Chip(f"{dem[tt]} {nhap_lieu.NHAN_TRANG_THAI[tt].lower()}", _TONG[tt]))
        self.hang_tong.addStretch(1)

        self.bang.setRowCount(0)
        ky_hieu = {d["id"]: d["ky_hieu_day_du"] for d in self.kho.cay_don_vi()}
        for d in kq.dong:
            i = self.bang.rowCount()
            self.bang.insertRow(i)
            nt = ", ".join(f"{QUAN_HE[n['quan_he']]} {so_dien_thoai.dinh_dang(n['so_dien_thoai'])}"
                           for n in d.nguoi_than)
            gia_tri = [str(d.dong_excel), "", d.ho_ten, KY_HIEU_CAP_BAC.get(d.cap_bac, d.cap_bac), d.chuc_vu,
                       ky_hieu.get(d.don_vi_id, d.don_vi_chu), nt, d.ghi_chu]
            for j, v in enumerate(gia_tri):
                o = QTableWidgetItem(v)
                if j == 7 and d.loi:
                    o.setForeground(QColor(M.DO))
                elif j == 7:
                    o.setForeground(QColor(M.HO_PHACH))
                if j in (6, 7) and v:
                    o.setToolTip(v)
                self.bang.setItem(i, j, o)
            chip = Chip(nhap_lieu.NHAN_TRANG_THAI[d.trang_thai], _TONG[d.trang_thai])
            o_chip = QLabel()
            h = QHBoxLayout(o_chip)
            h.setContentsMargins(6, 0, 0, 0)
            h.addWidget(chip, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self.bang.setCellWidget(i, 1, o_chip)
        so = len(kq.dong_se_nhap)
        self.nut_nhap.setText(f"Nhập {so} quân nhân" if so else "Không có dòng hợp lệ")
        self.nut_nhap.setEnabled(so > 0)
        am_thanh.phat("loi" if kq.loi_chung else ("canh_bao" if dem[nhap_lieu.LOI] else "thong_tin"))

    def nhap(self) -> None:
        dem = self.kq.dem()
        if dem[nhap_lieu.LOI] and not hoi_xac_nhan(
                self, "Bỏ qua các dòng lỗi?",
                f"Có {dem[nhap_lieu.LOI]} dòng lỗi sẽ không được nhập. Vẫn nhập {len(self.kq.dong_se_nhap)} dòng hợp lệ?",
                "Vẫn nhập"):
            return
        ds = [{"ho_ten": d.ho_ten, "cap_bac": d.cap_bac, "chuc_vu": d.chuc_vu, "don_vi_id": d.don_vi_id,
               "que_quan": d.que_quan, "ngay_nhap_ngu": d.ngay_nhap_ngu, "nguoi_than": d.nguoi_than}
              for d in self.kq.dong_se_nhap]
        self.so_da_nhap = self.kho.nhap_quan_nhan_lo(ds)
        self.so_bo_qua = dem[nhap_lieu.BO_QUA] + dem[nhap_lieu.LOI]
        self.accept()
