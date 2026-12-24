"""Dữ liệu mẫu để chạy thử và chụp giao diện: tên giả ghép ngẫu nhiên, số điện thoại giả (đầu 0900…).

Cơ cấu gọn: Ban chỉ huy (3), 3 trung đội × (1 bt + 2 tiểu đội × 6), 1 tiểu đội cối × 5 – 47 người, trong đó 41 chiến sĩ
được tính vào gọi điện. Sổ gọi 6 tuần gần nhất: phần lớn gọi đều, vài người có dấu hiệu cần quan tâm (``CAN_QUAN_TAM``).
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.nghiep_vu.thoi_gian import THU

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương", "Lý"]
DEM = ["Văn", "Đức", "Minh", "Quang", "Hữu", "Thanh", "Công", "Xuân", "Ngọc", "Tiến"]
TEN = ["An", "Bình", "Cường", "Dũng", "Hải", "Hiếu", "Hùng", "Khánh", "Long", "Nam", "Phong", "Quân", "Sơn",
       "Thắng", "Tuấn", "Việt", "Vinh", "Đạt", "Huy", "Trung", "Kiên", "Lâm", "Toàn", "Tùng"]
TEN_NU = ["Lan", "Hoa", "Hương", "Mai", "Thảo", "Hằng", "Nga", "Yến", "Linh", "Trang"]
QUE = ["Hà Nội", "Nam Định", "Thái Bình", "Nghệ An", "Thanh Hoá", "Hải Dương", "Bắc Ninh", "Hà Tĩnh", "Phú Thọ"]


GHI_CHU_MAU = "Nhà có người ốm, cần động viên thêm"
# thứ tự chiến sĩ → tình huống dựng sẵn để thấy các dấu hiệu ở màn Lịch sử cuộc gọi
CAN_QUAN_TAM = {4: "chua_goi", 11: "nghi_25", 17: "nghi_13", 22: "thua_dan", 28: "khong_nghe", 35: "ghi_chu"}


def nap(kho: Kho, hom_nay: date | None = None, hat_giong: int = 7) -> bool:
    """Nạp nếu CSDL đang trống. Trả True nếu đã nạp."""
    if not kho.trong():
        return False
    ngau_nhien = random.Random(hat_giong)
    hom_nay = hom_nay or date.today()
    c = kho.dai_doi()["id"]
    kho.sua_don_vi(c, "Đại đội 1", "c1")

    da_dung: set[str] = set()

    def ten_gia(nu: bool = False) -> str:
        if nu:
            return f"{ngau_nhien.choice(HO)} Thị {ngau_nhien.choice(TEN_NU)}"
        while True:             # chiến sĩ không trùng họ tên cho dễ nhìn
            ten = f"{ngau_nhien.choice(HO)} {ngau_nhien.choice(DEM)} {ngau_nhien.choice(TEN)}"
            if ten not in da_dung:
                da_dung.add(ten)
                return ten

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
    for cb, cv in (("dai_uy", "ct"), ("dai_uy", "ctv"), ("thuong_uy", "pct")):
        them(bch, cb, cv)
    for so_b in (1, 2, 3):
        b = kho.them_don_vi(f"Trung đội {so_b}", f"b{so_b}", "trung_doi", c)
        them(b, "trung_uy" if so_b == 1 else "thieu_uy", "bt")
        for so_a in (1, 2):
            a = kho.them_don_vi(f"Tiểu đội {so_a}", f"a{so_a}", "tieu_doi", b)
            them(a, "trung_si", "at")
            for _ in range(5):
                them(a, ngau_nhien.choice(["binh_nhi", "binh_nhi", "binh_nhat", "ha_si"]), "cs")
    a = kho.them_don_vi("Tiểu đội cối 60", "a.CO60", "tieu_doi", c)
    them(a, "trung_si", "kđt")
    for _ in range(4):
        them(a, ngau_nhien.choice(["binh_nhi", "binh_nhat"]), "cs")
    kho.nhap_quan_nhan_lo([{**qn, "nguoi_than": nt} for qn, nt in nguoi])
    _nap_cuoc_goi(kho, ngau_nhien, hom_nay)
    return True


def _co_goi(tinh_huong: str | None, thoi_quen: float, nghi: int, lui: int, ngau_nhien: random.Random) -> bool:
    """Chiến sĩ có gọi ở buổi cách đây ``lui`` ngày không; ``nghi``: số buổi liền trước không gọi."""
    if tinh_huong == "chua_goi" or (tinh_huong or "").startswith("nghi_") and lui < int(tinh_huong[5:]):
        return False
    if tinh_huong == "thua_dan":
        return lui >= 14 or 6 <= lui <= 8
    if tinh_huong == "khong_nghe" and lui < 7:
        return True
    return nghi >= 2 or ngau_nhien.random() < thoi_quen


def _nap_cuoc_goi(kho: Kho, ngau_nhien: random.Random, hom_nay: date) -> None:
    """Buổi gọi tối Thứ Ba, Thứ Năm, Chủ nhật trong 6 tuần qua; mỗi chiến sĩ có thói quen gọi khác nhau."""
    ds = kho.danh_sach_quan_nhan(chi_chien_si=True)
    thoi_quen = {q["id"]: ngau_nhien.choice([0.4, 0.45, 0.5, 0.55, 0.6, 0.9]) for q in ds}
    tinh_huong = {q["id"]: CAN_QUAN_TAM.get(i) for i, q in enumerate(ds)}
    danh_ba = {q["id"]: kho.danh_ba(q["id"]) for q in ds}
    nghi = dict.fromkeys(thoi_quen, 0)
    with kho.giao_dich() as kn:
        for lui in range(41, -1, -1):
            ngay = hom_nay - timedelta(days=lui)
            if ngay.weekday() not in (1, 3, 6) or (ngay == hom_nay and datetime.now().hour < 20):
                continue
            buoi = kn.execute(
                "INSERT INTO buoi_goi(ten, ngay, gio_bat_dau, gio_ket_thuc, trang_thai, nguoi_phu_trach) "
                "VALUES (?, ?, '19:00', '20:30', 'da_ket_thuc', 'ctv')",
                (f"Tối {THU[ngay.weekday()]} {ngay:%d/%m}", ngay.isoformat())).lastrowid
            gio = datetime.combine(ngay, datetime.min.time()).replace(hour=19)
            for q in ngau_nhien.sample(ds, len(ds)):
                th = tinh_huong[q["id"]]
                if not _co_goi(th, thoi_quen[q["id"]], nghi[q["id"]], lui, ngau_nhien):
                    nghi[q["id"]] += 1
                    continue
                nghi[q["id"]] = 0
                nt = ngau_nhien.choice(danh_ba[q["id"]])
                khong_nghe = lui < 7 if th == "khong_nghe" else th is None and ngau_nhien.random() < 0.04
                giay = 0 if khong_nghe else int(ngau_nhien.triangular(90, 600, 280))
                ghi_chu = GHI_CHU_MAU if th == "ghi_chu" and lui < 7 else ""
                gio += timedelta(seconds=ngau_nhien.randint(20, 90))
                kn.execute(
                    "INSERT INTO cuoc_goi(buoi_goi_id, quan_nhan_id, nguoi_than_id, so_dien_thoai, ten_nguoi_nghe, "
                    "quan_he, bat_dau_luc, ket_thuc_luc, thoi_luong, thoi_luong_cho_phep, ket_qua, ghi_chu, nguoi_ghi) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 300, ?, ?, 'ctv')",
                    (buoi, q["id"], nt["id"], nt["so_dien_thoai"], nt["ho_ten"], nt["quan_he"],
                     gio.isoformat(timespec="seconds"), (gio + timedelta(seconds=giay)).isoformat(timespec="seconds"),
                     giay, "khong_nghe_may" if khong_nghe else "da_goi", ghi_chu))
