"""Thống kê theo kỳ (buổi, tuần, tháng, toàn bộ): gộp các cuộc gọi thành số liệu cho màn Thống kê. Thuần Python.

Quy ước:
  * Số cuộc, thời gian chỉ tính cuộc ``da_goi``. Cuộc không nghe máy đếm riêng.
  * Tỷ lệ "được gọi" tính trên số chiến sĩ ĐANG công tác (không tính cán bộ); người đã chuyển, ra quân vẫn góp vào số cuộc, thời gian cũ.
  * Đơn vị của một cuộc là đơn vị hiện tại của chiến sĩ.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from quanlygoidien.nghiep_vu.buoi_goi import goi_nhieu
from quanlygoidien.nghiep_vu.danh_muc import KET_QUA_TINH_LA_DA_GOI
from quanlygoidien.nghiep_vu.thoi_gian import thang_chua, tuan_chua

LOAI_KY = {"buoi": "Buổi", "tuan": "Tuần", "thang": "Tháng", "tat_ca": "Toàn bộ"}
KY_TRUOC = {"buoi": "buổi trước", "tuan": "tuần trước", "thang": "tháng trước"}
MUC_THOI_LUONG = [(0, 2), (2, 4), (4, 6), (6, 8), (8, 10), (10, None)]    # phút


@dataclass(frozen=True)
class Cuoc:
    quan_nhan_id: int
    don_vi_id: int
    buoi_id: int | None
    ngay: date
    giay: int
    quan_he: str
    ket_qua: str = "da_goi"
    con_cong_tac: bool = True

    @property
    def da_goi(self) -> bool:
        return self.ket_qua in KET_QUA_TINH_LA_DA_GOI


@dataclass(frozen=True)
class Ky:
    loai: str                    # khoá của LOAI_KY
    tu: date
    den: date
    nhan: str                    # chữ đầy đủ: "Tuần 21/12 – 27/12/2026"
    ngan: str                    # nhãn dưới cột: "21/12"
    buoi_id: int | None = None

    def chua(self, c: Cuoc) -> bool:
        return c.buoi_id == self.buoi_id if self.loai == "buoi" else self.tu <= c.ngay <= self.den

    def giao(self, khac: "Ky") -> bool:
        """Hai kỳ có chung ngày (tô nổi các cột thuộc kỳ đang xem)."""
        if self.loai == khac.loai == "buoi":
            return self.buoi_id == khac.buoi_id
        return self.tu <= khac.den and khac.tu <= self.den


def ky_tuan(ngay: date) -> Ky:
    tu, den = tuan_chua(ngay)
    return Ky("tuan", tu, den, f"Tuần {tu:%d/%m} – {den:%d/%m/%Y}", f"{tu:%d/%m}")


def ky_thang(ngay: date) -> Ky:
    tu, den = thang_chua(ngay)
    return Ky("thang", tu, den, f"Tháng {tu.month}/{tu.year}", f"T{tu.month}")


def ky_buoi(buoi: dict) -> Ky:
    ngay = date.fromisoformat(buoi["ngay"])
    return Ky("buoi", ngay, ngay, f"{buoi['ten']}  ({ngay:%d/%m/%Y})", f"{ngay:%d/%m}", buoi["id"])


def cac_ky(loai: str, cuoc: list[Cuoc], cac_buoi: list[dict], hom_nay: date) -> list[Ky]:
    """Mọi kỳ có thể xem, cũ trước mới sau. ``cac_buoi`` xếp cũ trước. Chưa có cuộc nào: kỳ hiện tại."""
    dau = min((c.ngay for c in cuoc), default=hom_nay)
    cuoi = max(hom_nay, max((c.ngay for c in cuoc), default=hom_nay))
    if loai == "buoi":
        co = {c.buoi_id for c in cuoc if c.da_goi}
        return [ky_buoi(b) for b in cac_buoi if b["id"] in co]
    if loai == "tat_ca":
        return [Ky("tat_ca", dau, cuoi, f"{dau:%d/%m/%Y} – {cuoi:%d/%m/%Y}", "")]
    tao = ky_tuan if loai == "tuan" else ky_thang
    ds, moc = [], dau
    while not ds or ds[-1].den < cuoi:
        ds.append(tao(moc))
        moc = ds[-1].den + timedelta(days=1)
    return ds


@dataclass
class TomTat:
    quan_so: int = 0
    duoc_goi: int = 0       # người đang công tác có ít nhất một cuộc
    so_nguoi: int = 0       # mọi người có cuộc gọi, kể cả đã chuyển
    so_cuoc: int = 0
    tong_giay: int = 0
    khong_nghe: int = 0     # cuộc không nghe máy / không liên lạc được

    @property
    def chua_goi(self) -> int:
        return self.quan_so - self.duoc_goi

    @property
    def ti_le(self) -> float:
        return self.duoc_goi / self.quan_so if self.quan_so else 0.0

    @property
    def binh_quan_giay(self) -> float:
        return self.tong_giay / self.so_cuoc if self.so_cuoc else 0.0


def tom_tat(cuoc: list[Cuoc], quan_so: int) -> TomTat:
    da = [c for c in cuoc if c.da_goi]
    return TomTat(quan_so, len({c.quan_nhan_id for c in da if c.con_cong_tac}), len({c.quan_nhan_id for c in da}),
                  len(da), sum(c.giay for c in da), len(cuoc) - len(da))


def theo_ky(cuoc: list[Cuoc], cac_ky_: list[Ky], quan_so: int) -> list[tuple[Ky, TomTat]]:
    """Số liệu từng kỳ cho biểu đồ diễn biến (duyệt danh sách cuộc một lần)."""
    ro: dict[int, list[Cuoc]] = defaultdict(list)
    theo_buoi = {k.buoi_id: i for i, k in enumerate(cac_ky_) if k.loai == "buoi"}
    for c in cuoc:
        if theo_buoi:
            i = theo_buoi.get(c.buoi_id)
        else:
            i = next((i for i, k in enumerate(cac_ky_) if k.chua(c)), None)
        if i is not None:
            ro[i].append(c)
    return [(k, tom_tat(ro[i], quan_so)) for i, k in enumerate(cac_ky_)]


def nhanh_don_vi(cay: list[dict]) -> dict[int, set[int]]:
    """Đơn vị → tập id của nó và mọi đơn vị con cháu."""
    nhanh = {d["id"]: {d["id"]} for d in cay}
    for d in reversed(cay):             # con đứng sau cha
        if d["cha_id"] in nhanh:
            nhanh[d["cha_id"]] |= nhanh[d["id"]]
    return nhanh


@dataclass
class DongDonVi:
    id: int
    ten: str
    don_vi: set[int]        # các đơn vị gộp vào dòng
    dang_chon: bool = False
    mo_duoc: bool = False   # bấm để xem riêng


def dong_don_vi(cay: list[dict], chon: int | None) -> list[DongDonVi]:
    """Các dòng so sánh: đơn vị con của đơn vị đang xem, thêm dòng "Trực thuộc" cho người không ở đơn vị con nào.
    Đơn vị không có con (tiểu đội): so với các đơn vị cùng cấp."""
    theo_id = {d["id"]: d for d in cay}
    nhanh = nhanh_don_vi(cay)
    goc = theo_id.get(chon) or next(d for d in cay if d["cha_id"] is None)
    con = [d for d in cay if d["cha_id"] == goc["id"]]
    noi = None
    if not con and goc["cha_id"] in theo_id:
        noi, goc = goc["id"], theo_id[goc["cha_id"]]
        con = [d for d in cay if d["cha_id"] == goc["id"]]
    ds = [DongDonVi(d["id"], d["ten"], nhanh[d["id"]], d["id"] == noi, d["id"] != noi) for d in con]
    if goc["so_chien_si"]:
        ds.insert(0, DongDonVi(goc["id"], f"Trực thuộc {goc['ky_hieu']}" if con else goc["ten"], {goc["id"]}))
    return ds


def phan_bo_so_cuoc(nguoi: list["Nguoi"]) -> list[tuple[str, int]]:
    """Bao nhiêu người có 0, 1, 2, 3, 4, từ 5 cuộc trong kỳ."""
    dem = Counter(min(n.so_cuoc, 5) for n in nguoi)
    cao = max([i for i in dem if dem[i]], default=0)
    return [("5+" if i == 5 else str(i), dem[i]) for i in range(max(cao, 2) + 1)]


def phan_bo_thoi_luong(cuoc: list[Cuoc]) -> list[tuple[str, int]]:
    """Bao nhiêu cuộc dài dưới 2 phút, 2–4 phút…"""
    dem = [0] * len(MUC_THOI_LUONG)
    for c in cuoc:
        if c.da_goi:
            dem[min(c.giay // 120, len(dem) - 1)] += 1
    nhan = [f"trên {a}" if b is None else f"dưới {b}" if a == 0 else f"{a}–{b}" for a, b in MUC_THOI_LUONG]
    return list(zip(nhan, dem))


def theo_quan_he(cuoc: list[Cuoc]) -> list[tuple[str, int, int]]:
    """(mã quan hệ, số cuộc, tổng giây), nhiều trước."""
    so, giay = Counter(), Counter()
    for c in cuoc:
        if c.da_goi:
            so[c.quan_he] += 1
            giay[c.quan_he] += c.giay
    return [(q, n, giay[q]) for q, n in so.most_common()]


@dataclass
class Nguoi:
    """Một dòng bảng chi tiết: quân nhân đang công tác và số liệu trong kỳ."""

    id: int
    ho_ten: str
    don_vi: str
    don_vi_id: int
    lan_cuoi: str | None
    so_cuoc: int = 0
    tong_giay: int = 0
    quan_he: Counter = field(default_factory=Counter)
    nhom: str = "vua"       # chua | it | vua | nhieu


def theo_nguoi(quan_nhan: list[dict], cuoc: list[Cuoc]) -> list[Nguoi]:
    """Số liệu từng người và xếp nhóm so với bình quân của chính nhóm đang xem."""
    ds = {q["id"]: Nguoi(q["id"], q["ho_ten"], q["ky_hieu_don_vi"], q["don_vi_id"], q["lan_goi_cuoi"])
          for q in quan_nhan}
    for c in cuoc:
        n = ds.get(c.quan_nhan_id)
        if n and c.da_goi:
            n.so_cuoc += 1
            n.tong_giay += c.giay
            n.quan_he[c.quan_he] += 1
    tb = sum(n.so_cuoc for n in ds.values()) / len(ds) if ds else 0
    for n in ds.values():
        n.nhom = ("chua" if not n.so_cuoc else "nhieu" if goi_nhieu(n.so_cuoc, tb)
                  else "it" if n.so_cuoc <= tb / 2 else "vua")
    return list(ds.values())
