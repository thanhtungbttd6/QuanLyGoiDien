"""Cơ sở dữ liệu SQLite cục bộ (thư viện chuẩn ``sqlite3``). Một file duy nhất, không máy chủ.

Đổi lược đồ: tăng ``PHIEN_BAN_LUOC_DO`` và viết bước nâng cấp trong ``_nang_cap`` – không xoá dữ liệu cũ.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from quanlygoidien.nghiep_vu.quan_nhan import la_chien_si

PHIEN_BAN_LUOC_DO = 2

LUOC_DO = """
-- Khoá – giá trị: tên đơn vị, cài đặt (ngưỡng thống kê, thời lượng mặc định…), phiên bản lược đồ.
CREATE TABLE IF NOT EXISTS thong_tin (
    khoa TEXT PRIMARY KEY,
    gia_tri TEXT NOT NULL
);

-- Cây đơn vị: một đại đội gốc → trung đội / bộ phận → tiểu đội (tiểu đội hoả lực có thể trực thuộc đại đội).
CREATE TABLE IF NOT EXISTS don_vi (
    id INTEGER PRIMARY KEY,
    ten TEXT NOT NULL,
    ky_hieu TEXT NOT NULL,               -- c1, b1, a1, a.ĐL…
    cap TEXT NOT NULL,                   -- danh_muc.CAP_DON_VI
    cha_id INTEGER REFERENCES don_vi(id) ON DELETE RESTRICT,
    thu_tu INTEGER NOT NULL DEFAULT 0,
    dang_dung INTEGER NOT NULL DEFAULT 1 CHECK (dang_dung IN (0, 1))
);

CREATE TABLE IF NOT EXISTS quan_nhan (
    id INTEGER PRIMARY KEY,
    ho_ten TEXT NOT NULL,
    cap_bac TEXT NOT NULL DEFAULT '',    -- mã trong danh_muc.CAP_BAC
    chuc_vu TEXT NOT NULL DEFAULT '',
    don_vi_id INTEGER NOT NULL REFERENCES don_vi(id) ON DELETE RESTRICT,
    ngay_sinh TEXT,
    ngay_nhap_ngu TEXT,
    que_quan TEXT NOT NULL DEFAULT '',
    trang_thai TEXT NOT NULL DEFAULT 'dang_cong_tac',
    ghi_chu TEXT NOT NULL DEFAULT '',
    tao_luc TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    cap_nhat_luc TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS ix_quan_nhan_don_vi ON quan_nhan(don_vi_id, trang_thai);

-- Danh bạ người thân của từng chiến sĩ: số được phép gọi.
CREATE TABLE IF NOT EXISTS nguoi_than (
    id INTEGER PRIMARY KEY,
    quan_nhan_id INTEGER NOT NULL REFERENCES quan_nhan(id) ON DELETE CASCADE,
    ho_ten TEXT NOT NULL DEFAULT '',
    quan_he TEXT NOT NULL,               -- danh_muc.QUAN_HE
    so_dien_thoai TEXT NOT NULL,         -- chuẩn hoá: chỉ chữ số, bắt đầu bằng 0
    lien_he_chinh INTEGER NOT NULL DEFAULT 0 CHECK (lien_he_chinh IN (0, 1)),
    dang_dung INTEGER NOT NULL DEFAULT 1 CHECK (dang_dung IN (0, 1)),
    ghi_chu TEXT NOT NULL DEFAULT '',
    tao_luc TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (quan_nhan_id, so_dien_thoai)
);
CREATE INDEX IF NOT EXISTS ix_nguoi_than_so ON nguoi_than(so_dien_thoai);

-- Buổi gọi: mỗi tối giờ đọc báo, xem tin đơn vị tổ chức cho chiến sĩ gọi về nhà (tương tự "đợt thăm").
CREATE TABLE IF NOT EXISTS buoi_goi (
    id INTEGER PRIMARY KEY,
    ten TEXT NOT NULL,
    ngay TEXT NOT NULL,                  -- YYYY-MM-DD
    gio_bat_dau TEXT NOT NULL,           -- HH:MM (dự kiến)
    gio_ket_thuc TEXT,                   -- HH:MM (dự kiến)
    thoi_luong_cho_phep INTEGER NOT NULL DEFAULT 300,  -- giây / cuộc, dùng cho đếm ngược
    dia_diem TEXT NOT NULL DEFAULT '',
    nguoi_phu_trach TEXT NOT NULL DEFAULT '',
    trang_thai TEXT NOT NULL DEFAULT 'ke_hoach',       -- danh_muc.TRANG_THAI_BUOI_GOI
    ghi_chu TEXT NOT NULL DEFAULT '',
    bat_dau_luc TEXT,                    -- thời điểm thực tế mở buổi
    ket_thuc_luc TEXT,                   -- thời điểm thực tế đóng buổi
    so_may INTEGER NOT NULL DEFAULT 0,   -- số máy điện thoại đang bày ra trong buổi (tối đa 8)
    tao_luc TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS ix_buoi_goi_ngay ON buoi_goi(ngay);

-- Danh sách chiến sĩ dự kiến được gọi trong buổi (tương tự "đăng ký dự kiến" của đợt thăm).
CREATE TABLE IF NOT EXISTS buoi_goi_du_kien (
    buoi_goi_id INTEGER NOT NULL REFERENCES buoi_goi(id) ON DELETE CASCADE,
    quan_nhan_id INTEGER NOT NULL REFERENCES quan_nhan(id) ON DELETE CASCADE,
    thu_tu INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (buoi_goi_id, quan_nhan_id)
);

-- Cuộc gọi: một dòng của cuốn sổ. Lưu kèm bản chụp tên / số / quan hệ người nghe tại thời điểm gọi,
-- để sửa hay xoá danh bạ về sau không làm sai lịch sử.
CREATE TABLE IF NOT EXISTS cuoc_goi (
    id INTEGER PRIMARY KEY,
    buoi_goi_id INTEGER REFERENCES buoi_goi(id) ON DELETE SET NULL,   -- NULL = gọi ngoài buổi (đột xuất)
    quan_nhan_id INTEGER NOT NULL REFERENCES quan_nhan(id) ON DELETE RESTRICT,
    nguoi_than_id INTEGER REFERENCES nguoi_than(id) ON DELETE SET NULL, -- NULL = số ngoài danh bạ
    so_dien_thoai TEXT NOT NULL,
    ten_nguoi_nghe TEXT NOT NULL DEFAULT '',
    quan_he TEXT NOT NULL DEFAULT '',
    bat_dau_luc TEXT NOT NULL,           -- YYYY-MM-DDTHH:MM:SS
    ket_thuc_luc TEXT,
    thoi_luong INTEGER,                  -- giây, tính khi kết thúc
    che_do_dem TEXT NOT NULL DEFAULT 'dem_nguoc',  -- danh_muc.CHE_DO_DEM
    thoi_luong_cho_phep INTEGER,         -- giây (đếm ngược)
    ket_qua TEXT NOT NULL DEFAULT 'da_goi',         -- danh_muc.KET_QUA_CUOC_GOI
    ghi_chu TEXT NOT NULL DEFAULT '',
    nguoi_ghi TEXT NOT NULL DEFAULT '',
    may INTEGER,                         -- gọi trên máy số mấy của buổi
    tao_luc TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS ix_cuoc_goi_quan_nhan ON cuoc_goi(quan_nhan_id, bat_dau_luc);
CREATE INDEX IF NOT EXISTS ix_cuoc_goi_bat_dau ON cuoc_goi(bat_dau_luc);
CREATE INDEX IF NOT EXISTS ix_cuoc_goi_buoi ON cuoc_goi(buoi_goi_id);
CREATE INDEX IF NOT EXISTS ix_cuoc_goi_so ON cuoc_goi(so_dien_thoai);

-- Tài khoản cán bộ (đăng nhập làm ở bước sau; một máy, ít tài khoản).
CREATE TABLE IF NOT EXISTS nguoi_dung (
    ten_dang_nhap TEXT PRIMARY KEY,
    ho_ten TEXT NOT NULL,
    cap_bac TEXT NOT NULL DEFAULT '',
    chuc_vu TEXT NOT NULL DEFAULT '',
    vai_tro TEXT NOT NULL DEFAULT 'quan_tri',      -- quan_tri | ghi_so
    mat_khau_bam TEXT NOT NULL,
    muoi TEXT NOT NULL,
    dang_dung INTEGER NOT NULL DEFAULT 1 CHECK (dang_dung IN (0, 1))
);

-- Nhật ký thao tác: ai sửa / xoá gì, lúc nào.
CREATE TABLE IF NOT EXISTS nhat_ky (
    id INTEGER PRIMARY KEY,
    luc TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    nguoi TEXT NOT NULL DEFAULT '',
    hanh_dong TEXT NOT NULL,             -- them | sua | xoa | nhap_excel | sao_luu…
    doi_tuong TEXT NOT NULL,             -- tên bảng
    doi_tuong_id INTEGER,
    chi_tiet TEXT NOT NULL DEFAULT ''
);
"""


def mo(duong_dan: Path | str) -> sqlite3.Connection:
    """Mở (và khởi tạo nếu cần) CSDL."""
    ket_noi = sqlite3.connect(str(duong_dan))
    ket_noi.row_factory = sqlite3.Row
    ket_noi.create_function("la_chien_si", 2, la_chien_si, deterministic=True)
    chuan_bi(ket_noi)
    return ket_noi


def chuan_bi(ket_noi: sqlite3.Connection) -> None:
    """Tạo bảng còn thiếu và nâng cấp; gọi khi mở sổ và sau khi khôi phục bản sao lưu."""
    ket_noi.execute("PRAGMA foreign_keys = ON")
    ket_noi.execute("PRAGMA journal_mode = WAL")
    ket_noi.executescript(LUOC_DO)
    _nang_cap(ket_noi)
    ket_noi.execute(
        "INSERT INTO thong_tin(khoa, gia_tri) VALUES ('phien_ban_luoc_do', ?) "
        "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (str(PHIEN_BAN_LUOC_DO),),
    )
    ket_noi.commit()


def _nang_cap(ket_noi: sqlite3.Connection) -> None:
    """Nâng cấp CSDL tạo bởi phiên bản cũ, giữ nguyên dữ liệu.

    1 → 2: thêm ``buoi_goi.so_may``, ``cuoc_goi.may``.
    """
    for bang, cot, kieu in (("buoi_goi", "so_may", "INTEGER NOT NULL DEFAULT 0"), ("cuoc_goi", "may", "INTEGER")):
        if cot not in {d["name"] for d in ket_noi.execute(f"PRAGMA table_info({bang})")}:
            ket_noi.execute(f"ALTER TABLE {bang} ADD COLUMN {cot} {kieu}")
