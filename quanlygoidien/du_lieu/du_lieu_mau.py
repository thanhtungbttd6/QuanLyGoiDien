"""Dữ liệu mẫu để chạy thử và chụp giao diện: tên giả, số điện thoại giả (đầu 0900…).

35 chiến sĩ, không có cán bộ: 3 trung đội × 2 tiểu đội × 5 và 1 tiểu đội cối × 5. Sổ gọi có 5 buổi đã kết thúc trong
7 ngày gần nhất, mỗi buổi 23 – 27 người. Mọi chiến sĩ đều đã gọi ở một trong hai buổi cuối (tối qua và tối hôm kia).
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta

from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.nghiep_vu.buoi_goi import goi_y_ten

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương", "Lý"]
DEM = ["Văn", "Đức", "Minh", "Quang", "Hữu", "Thanh", "Công", "Xuân", "Ngọc", "Tiến"]
TEN = ["An", "Bình", "Cường", "Dũng", "Hải", "Hiếu", "Hùng", "Khánh", "Long", "Nam", "Phong", "Quân", "Sơn",
       "Thắng", "Tuấn", "Việt", "Vinh", "Đạt", "Huy", "Trung", "Kiên", "Lâm", "Toàn", "Tùng", "Phúc", "Khôi",
       "Nghĩa", "Thịnh", "Tú", "Duy", "Hoàng", "Bách", "Trường", "Đông", "Mạnh"]
TEN_NU = ["Lan", "Hoa", "Hương", "Mai", "Thảo", "Hằng", "Nga", "Yến", "Linh", "Trang"]
QUE = ["Hà Nội", "Nam Định", "Thái Bình", "Nghệ An", "Thanh Hoá", "Hải Dương", "Bắc Ninh", "Hà Tĩnh", "Phú Thọ"]
CAP_BAC_CS = ["binh_nhi", "binh_nhat", "binh_nhi", "binh_nhat"]      # 4 chiến sĩ sau tiểu đội trưởng
NGUOI_THU_BA = ["chi", "nguoi_yeu", "anh", "ba"]                      # mẹ, bố ai cũng có; cứ ba người thêm một số

BUOI = [(7, 24), (5, 26), (4, 23), (2, 27), (1, 25)]                  # (cách hôm nay mấy ngày, số người gọi)
SO_MAY = 4
GIO_BAT_DAU, GIO_KET_THUC = "19:00", "20:00"
# (buổi thứ mấy, người gọi thứ mấy của buổi) → ghi chú
GHI_CHU = {(3, 6): "Bố mới mổ, gia đình đang lo, cần động viên thêm", (4, 15): "Nhà có việc, xin gọi lại cuối tuần"}


def nap(kho: Kho, hom_nay: date | None = None, hat_giong: int = 41) -> bool:
    """Nạp nếu CSDL đang trống. Trả True nếu đã nạp."""
    if not kho.trong():
        return False
    ngau_nhien = random.Random(hat_giong)
    hom_nay = hom_nay or date.today()
    c = kho.dai_doi()["id"]
    kho.sua_don_vi(c, "Đại đội 1", "c1")
    tieu_doi = []
    for so_b in (1, 2, 3):
        b = kho.them_don_vi(f"Trung đội {so_b}", f"b{so_b}", "trung_doi", c)
        tieu_doi += [(kho.them_don_vi(f"Tiểu đội {i}", f"a{i}", "tieu_doi", b), "at") for i in (1, 2)]
    tieu_doi.append((kho.them_don_vi("Tiểu đội cối 60", "a.CO60", "tieu_doi", c), "kđt"))

    ten = ngau_nhien.sample(TEN, len(TEN))          # 35 tên gọi khác nhau cho dễ tìm
    nam = hom_nay.year - (hom_nay.month < 3)        # đợt nhập ngũ tháng 2 gần nhất đã qua
    nguoi = []
    for don_vi, chi_huy in tieu_doi:
        for cap_bac, chuc_vu in [("trung_si", chi_huy)] + [(cb, "cs") for cb in CAP_BAC_CS]:
            nguoi.append(_nguoi(ngau_nhien, len(nguoi), ten[len(nguoi)], don_vi, cap_bac, chuc_vu, nam))
    kho.nhap_quan_nhan_lo(nguoi)
    _nap_cuoc_goi(kho, ngau_nhien, hom_nay)
    return True


def _nguoi(ngau_nhien: random.Random, i: int, ten: str, don_vi: int, cap_bac: str, chuc_vu: str, nam: int) -> dict:
    ho = ngau_nhien.choice(HO)
    so = lambda: "090" + "".join(str(ngau_nhien.randint(0, 9)) for _ in range(7))  # noqa: E731
    nu = lambda: f"{ngau_nhien.choice(HO)} Thị {ngau_nhien.choice(TEN_NU)}"  # noqa: E731
    nam_gioi = lambda: f"{ho} {ngau_nhien.choice(DEM)} {ngau_nhien.choice(TEN)}"  # noqa: E731
    than = [{"quan_he": "me", "ho_ten": nu(), "so_dien_thoai": so(), "lien_he_chinh": 1},
            {"quan_he": "bo", "ho_ten": nam_gioi(), "so_dien_thoai": so()}]
    if i % 3 == 0:
        qh = NGUOI_THU_BA[i // 3 % len(NGUOI_THU_BA)]
        than.append({"quan_he": qh, "ho_ten": nam_gioi() if qh == "anh" else nu(), "so_dien_thoai": so()})
    return {"ho_ten": f"{ho} {ngau_nhien.choice(DEM)} {ten}", "cap_bac": cap_bac, "chuc_vu": chuc_vu,
            "don_vi_id": don_vi, "que_quan": QUE[i * 5 % len(QUE)], "nguoi_than": than,
            "ngay_nhap_ngu": f"{nam if cap_bac == 'binh_nhi' else nam - 1}-02"}


def _chia_buoi(ngau_nhien: random.Random, ma: list[int]) -> list[list[int]]:
    """Ai gọi ở buổi nào. Xếp từ buổi cuối: buổi áp chót nhận hết người vắng buổi cuối, các buổi trước ưu tiên người
    đang có ít cuộc, thêm chút ngẫu nhiên để có người gọi nhiều, người gọi ít."""
    dem = dict.fromkeys(ma, 0)
    ds: list[list[int]] = []
    for _lui, so in reversed(BUOI):
        vang = set(ma) - set(ds[0]) if len(ds) == 1 else set()
        chon = sorted(ma, key=lambda q: (q not in vang, dem[q] + ngau_nhien.uniform(0, 3.4)))[:so]
        for q in chon:
            dem[q] += 1
        ds.append(ngau_nhien.sample(chon, so))
    return ds[::-1]


def _nap_cuoc_goi(kho: Kho, ngau_nhien: random.Random, hom_nay: date) -> None:
    """Mỗi buổi 4 máy gọi song song, từng máy hết người này đến người kia; vài lần đầu gia đình chưa nghe, gọi số khác."""
    danh_ba = {q["id"]: kho.danh_ba(q["id"]) for q in kho.danh_sach_quan_nhan()}
    with kho.giao_dich() as kn:
        for thu, ((lui, _so), nguoi) in enumerate(zip(BUOI, _chia_buoi(ngau_nhien, list(danh_ba)))):
            dau = datetime.fromisoformat(f"{hom_nay - timedelta(days=lui)}T{GIO_BAT_DAU}:00")
            buoi = kn.execute(
                "INSERT INTO buoi_goi(ten, ngay, gio_bat_dau, gio_ket_thuc, trang_thai, so_may, bat_dau_luc,"
                " ket_thuc_luc) VALUES (?, ?, ?, ?, 'da_ket_thuc', ?, ?, ?)",
                (goi_y_ten(dau), dau.date().isoformat(), GIO_BAT_DAU, GIO_KET_THUC, SO_MAY, dau.isoformat(),
                 f"{dau.date()}T{GIO_KET_THUC}:00")).lastrowid
            ranh = [dau + timedelta(seconds=20 + 15 * i) for i in range(SO_MAY)]
            for i, q in enumerate(nguoi):
                may = min(range(SO_MAY), key=ranh.__getitem__)
                nt = ngau_nhien.choices(danh_ba[q], [5, 3, 3][:len(danh_ba[q])])[0]
                if i % 12 == 5:                     # số đầu không nghe máy → gọi sang số còn lại
                    so_khac = next(x for x in danh_ba[q] if x is not nt)
                    _ghi(kn, buoi, may, q, so_khac, ranh[may], 0)
                    ranh[may] += timedelta(seconds=45)
                giay = int(ngau_nhien.triangular(170, 400, 295))
                _ghi(kn, buoi, may, q, nt, ranh[may], giay, GHI_CHU.get((thu, i), ""))
                ranh[may] += timedelta(seconds=giay + ngau_nhien.randint(25, 60))


def _ghi(kn, buoi: int, may: int, quan_nhan_id: int, nt: dict, luc: datetime, giay: int, ghi_chu: str = "") -> None:
    kn.execute(
        "INSERT INTO cuoc_goi(buoi_goi_id, may, quan_nhan_id, nguoi_than_id, so_dien_thoai, ten_nguoi_nghe, quan_he,"
        " bat_dau_luc, ket_thuc_luc, thoi_luong, thoi_luong_cho_phep, ket_qua, ghi_chu)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 300, ?, ?)",
        (buoi, may + 1, quan_nhan_id, nt["id"], nt["so_dien_thoai"], nt["ho_ten"], nt["quan_he"],
         luc.isoformat(timespec="seconds"), (luc + timedelta(seconds=giay or 25)).isoformat(timespec="seconds"), giay,
         "da_goi" if giay else "khong_nghe_may", ghi_chu))
