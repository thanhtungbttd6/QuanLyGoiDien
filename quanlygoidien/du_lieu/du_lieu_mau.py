"""Dữ liệu mẫu để chạy thử và chụp giao diện: tên giả ghép ngẫu nhiên, số điện thoại giả (đầu 0900…).

Cơ cấu: Ban chỉ huy (5), 3 trung đội × (1 bt + 3 tiểu đội × 9), 2 tiểu đội hoả lực trực thuộc × 7 – 103 người;
kèm danh bạ người thân và lịch sử cuộc gọi 5 tuần gần nhất để thấy số liệu thời gian gọi.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta

from quanlygoidien.du_lieu.kho import Kho

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương", "Lý"]
DEM = ["Văn", "Đức", "Minh", "Quang", "Hữu", "Thanh", "Công", "Xuân", "Ngọc", "Tiến"]
TEN = ["An", "Bình", "Cường", "Dũng", "Hải", "Hiếu", "Hùng", "Khánh", "Long", "Nam", "Phong", "Quân", "Sơn",
       "Thắng", "Tuấn", "Việt", "Vinh", "Đạt", "Huy", "Trung", "Kiên", "Lâm", "Toàn", "Tùng"]
TEN_NU = ["Lan", "Hoa", "Hương", "Mai", "Thảo", "Hằng", "Nga", "Yến", "Linh", "Trang"]
QUE = ["Hà Nội", "Nam Định", "Thái Bình", "Nghệ An", "Thanh Hoá", "Hải Dương", "Bắc Ninh", "Hà Tĩnh", "Phú Thọ"]


def nap(kho: Kho, hom_nay: date | None = None, hat_giong: int = 7) -> bool:
    """Nạp nếu CSDL đang trống. Trả True nếu đã nạp."""
    if not kho.trong():
        return False
    ngau_nhien = random.Random(hat_giong)
    hom_nay = hom_nay or date.today()
    c = kho.dai_doi()["id"]
    kho.sua_don_vi(c, "Đại đội 1", "c1")

    def ten_gia(nu: bool = False) -> str:
        if nu:
            return f"{ngau_nhien.choice(HO)} Thị {ngau_nhien.choice(TEN_NU)}"
        return f"{ngau_nhien.choice(HO)} {ngau_nhien.choice(DEM)} {ngau_nhien.choice(TEN)}"

    def so_gia() -> str:
        return "090" + "".join(str(ngau_nhien.randint(0, 9)) for _ in range(7))

    nguoi: list[tuple[dict, list[dict]]] = []

    def them(don_vi_id: int, cap_bac: str, chuc_vu: str) -> None:
        ho_ten = ten_gia()
        nt = [{"quan_he": "me", "ho_ten": ten_gia(True), "so_dien_thoai": so_gia(), "lien_he_chinh": 1}]
        if ngau_nhien.random() < 0.6:
            nt.append({"quan_he": "bo", "ho_ten": f"{ho_ten.split()[0]} {ngau_nhien.choice(DEM)} "
                                                  f"{ngau_nhien.choice(TEN)}", "so_dien_thoai": so_gia()})
        if ngau_nhien.random() < 0.25:
            nt.append({"quan_he": ngau_nhien.choice(["vo", "nguoi_yeu"]), "ho_ten": ten_gia(True),
                       "so_dien_thoai": so_gia()})
        nam = hom_nay.year - (1 if cap_bac in ("binh_nhat", "ha_si") else 0)
        nguoi.append(({"ho_ten": ho_ten, "cap_bac": cap_bac, "chuc_vu": chuc_vu, "don_vi_id": don_vi_id,
                       "que_quan": ngau_nhien.choice(QUE), "ngay_nhap_ngu": f"{nam}-02"}, nt))

    bch = kho.them_don_vi("Ban chỉ huy", "BCH", "bo_phan", c)
    for cb, cv in (("dai_uy", "ct"), ("thuong_uy", "pct"), ("dai_uy", "ctv"), ("trung_uy", "ctv/p"),
                   ("thuong_si", "y tá")):
        them(bch, cb, cv)
    for so_b in (1, 2, 3):
        b = kho.them_don_vi(f"Trung đội {so_b}", f"b{so_b}", "trung_doi", c)
        them(b, "thieu_uy", "bt")
        for so_a in (1, 2, 3):
            a = kho.them_don_vi(f"Tiểu đội {so_a}", f"a{so_a}", "tieu_doi", b)
            them(a, "trung_si", "at")
            for _ in range(8):
                them(a, ngau_nhien.choice(["binh_nhi", "binh_nhi", "binh_nhat", "ha_si"]), "cs")
    for ten, kh in (("Tiểu đội cối 60", "a.CO60"), ("Tiểu đội đại liên", "a.ĐL")):
        a = kho.them_don_vi(ten, kh, "tieu_doi", c)
        them(a, "trung_si", "kđt")
        for _ in range(6):
            them(a, ngau_nhien.choice(["binh_nhi", "binh_nhat"]), "cs")
    kho.nhap_quan_nhan_lo([{**qn, "nguoi_than": nt} for qn, nt in nguoi])
    _nap_cuoc_goi(kho, ngau_nhien, hom_nay)
    return True


def _nap_cuoc_goi(kho: Kho, ngau_nhien: random.Random, hom_nay: date) -> None:
    """Buổi gọi tối Thứ Ba, Thứ Năm, Chủ nhật trong 5 tuần qua; mỗi chiến sĩ có thói quen gọi khác nhau."""
    ds = kho.danh_sach_quan_nhan()
    thoi_quen = {q["id"]: ngau_nhien.choice([0.0, 0.15, 0.3, 0.45, 0.6, 0.6, 0.8]) for q in ds}
    danh_ba = {q["id"]: kho.danh_ba(q["id"]) for q in ds}
    with kho.giao_dich() as kn:
        for lui in range(35, -1, -1):
            ngay = hom_nay - timedelta(days=lui)
            if ngay.weekday() not in (1, 3, 6) or (ngay == hom_nay and datetime.now().hour < 20):
                continue
            buoi = kn.execute(
                "INSERT INTO buoi_goi(ten, ngay, gio_bat_dau, gio_ket_thuc, trang_thai, nguoi_phu_trach) "
                "VALUES (?, ?, '19:00', '20:30', 'da_ket_thuc', 'ctv')",
                (f"Tối {ngay:%d/%m}", ngay.isoformat())).lastrowid
            gio = datetime.combine(ngay, datetime.min.time()).replace(hour=19)
            for q in ds:
                if ngau_nhien.random() >= thoi_quen[q["id"]] or not danh_ba[q["id"]]:
                    continue
                nt = ngau_nhien.choice(danh_ba[q["id"]])
                giay = int(ngau_nhien.triangular(90, 720, 280))
                ket_qua = "da_goi" if ngau_nhien.random() > 0.06 else "khong_nghe_may"
                giay = giay if ket_qua == "da_goi" else 0
                gio += timedelta(seconds=ngau_nhien.randint(20, 90))
                kn.execute(
                    "INSERT INTO cuoc_goi(buoi_goi_id, quan_nhan_id, nguoi_than_id, so_dien_thoai, ten_nguoi_nghe, "
                    "quan_he, bat_dau_luc, ket_thuc_luc, thoi_luong, thoi_luong_cho_phep, ket_qua, nguoi_ghi) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 300, ?, 'ctv')",
                    (buoi, q["id"], nt["id"], nt["so_dien_thoai"], nt["ho_ten"], nt["quan_he"],
                     gio.isoformat(timespec="seconds"), (gio + timedelta(seconds=giay)).isoformat(timespec="seconds"),
                     giay, ket_qua))
