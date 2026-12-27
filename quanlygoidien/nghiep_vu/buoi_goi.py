"""Quy tắc buổi gọi và đồng hồ cuộc gọi. Thuần Python."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from quanlygoidien.nghiep_vu.thoi_gian import THU, dinh_dang_thoi_luong
from quanlygoidien.nghiep_vu.van_ban import gop_khoang_trang

SO_MAY_TOI_DA = 8
PHUT_TOAN_BUOI_MAC_DINH = 60
PHUT_MOI_CUOC_MAC_DINH = 5
PHUT_TOAN_BUOI_TOI_DA = 6 * 60
PHUT_MOI_CUOC_TOI_DA = 60
GIAY_SAP_HET = 30             # còn từng này giây thì thẻ máy chuyển hổ phách
GIO_COI_LA_TREO = 3           # cuộc "đang gọi" lâu hơn: phần mềm đã tắt giữa chừng
GIO_BUOI_BO_QUEN = 6          # buổi quá giờ kết thúc lâu hơn: phần mềm tắt đột ngột, tự đóng khi mở lại
NGAY_DUOC_MO_LAI = 1          # chỉ mở lại buổi của hôm nay, hôm qua: cuộc ghi thêm luôn mang ngày giờ hiện tại

# Các nhóm người CHỜ gọi trong buổi, theo thứ tự nên gọi: mã → (tên nhóm, vì sao)
NHOM_CHO = {
    "goi_lai": ("Cần gọi lại", "gia đình chưa nghe máy"),
    "uu_tien": ("Ưu tiên gọi trước", "buổi trước chưa được gọi"),
    "lan_luot": ("Gọi lần lượt", ""),
    "nhuong": ("Nên nhường lượt", "tuần này đã gọi nhiều"),
}


def goi_y_ten(luc: datetime) -> str:
    """``Tối Thứ Tư 23/12`` – theo buổi trong ngày."""
    buoi = "Sáng" if luc.hour < 11 else "Trưa" if luc.hour < 14 else "Chiều" if luc.hour < 18 else "Tối"
    return f"{buoi} {THU[luc.weekday()]} {luc:%d/%m}"


def kiem_tra_buoi_goi(du_lieu: dict) -> dict:
    """Vào: ten, ngay (date), gio_bat_dau (HH:MM), phut_toan_buoi, phut_moi_cuoc. Ra: các cột của ``buoi_goi``."""
    ten = gop_khoang_trang(du_lieu.get("ten"))
    if not ten:
        raise ValueError("Vui lòng đặt tên buổi gọi.")
    if len(ten) > 80:
        raise ValueError("Tên buổi gọi không được quá 80 ký tự.")
    toan_buoi, moi_cuoc = int(du_lieu["phut_toan_buoi"]), int(du_lieu["phut_moi_cuoc"])
    if not 5 <= toan_buoi <= PHUT_TOAN_BUOI_TOI_DA:
        raise ValueError(f"Thời gian toàn buổi từ 5 đến {PHUT_TOAN_BUOI_TOI_DA} phút.")
    if not 1 <= moi_cuoc <= PHUT_MOI_CUOC_TOI_DA:
        raise ValueError(f"Thời gian mỗi cuộc từ 1 đến {PHUT_MOI_CUOC_TOI_DA} phút.")
    if moi_cuoc > toan_buoi:
        raise ValueError("Thời gian mỗi cuộc không được dài hơn toàn buổi.")
    bat_dau = datetime.fromisoformat(f"{du_lieu['ngay'].isoformat()}T{du_lieu['gio_bat_dau']}:00")
    return {"ten": ten, "ngay": bat_dau.date().isoformat(), "gio_bat_dau": f"{bat_dau:%H:%M}",
            "gio_ket_thuc": f"{bat_dau + timedelta(minutes=toan_buoi):%H:%M}", "thoi_luong_cho_phep": moi_cuoc * 60}


def khung_gio(buoi: dict) -> tuple[datetime, datetime]:
    """(bắt đầu, kết thúc) theo quy định; giờ kết thúc nhỏ hơn giờ bắt đầu = sang ngày hôm sau."""
    ngay = date.fromisoformat(buoi["ngay"]).isoformat()
    dau = datetime.fromisoformat(f"{ngay}T{buoi['gio_bat_dau']}:00")
    cuoi = datetime.fromisoformat(f"{ngay}T{buoi['gio_ket_thuc'] or buoi['gio_bat_dau']}:00")
    return dau, cuoi if cuoi > dau else cuoi + timedelta(days=1)


@dataclass(frozen=True)
class DongHo:
    chu: str            # chữ trên mặt đồng hồ
    muc: str            # chay | sap_het | het_gio
    ti_le: float | None  # phần đã dùng 0..1 (None: bấm giờ, không giới hạn)
    troi: int           # số giây đã gọi


def dong_ho(cuoc: dict, luc: datetime) -> DongHo:
    """Trạng thái đồng hồ tính từ giờ bắt đầu lưu trong sổ, nên mở lại phần mềm vẫn đúng."""
    troi = max(0, int((luc - datetime.fromisoformat(cuoc["bat_dau_luc"])).total_seconds()))
    if cuoc["che_do_dem"] != "dem_nguoc" or not cuoc["thoi_luong_cho_phep"]:
        return DongHo(dinh_dang_thoi_luong(troi), "chay", None, troi)
    cho_phep = cuoc["thoi_luong_cho_phep"]
    con = cho_phep - troi
    if con <= 0:
        return DongHo(f"+{dinh_dang_thoi_luong(-con)}", "het_gio", 1.0, troi)
    return DongHo(dinh_dang_thoi_luong(con), "sap_het" if con <= GIAY_SAP_HET else "chay", troi / cho_phep, troi)


def goi_nhieu(so_cuoc_tuan: int, binh_quan_tuan: float) -> bool:
    """Gọi nhiều trong tuần: từ 2 cuộc trở lên và ít nhất gấp rưỡi bình quân toàn đơn vị."""
    return so_cuoc_tuan >= 2 and so_cuoc_tuan >= 1.5 * binh_quan_tuan


def xep_nhom(q: dict, co_buoi_truoc: bool) -> str:
    """Chiến sĩ đang ở nhóm nào trong buổi: ``dang`` (đang gọi), ``da`` (đã gọi) hoặc một mã của ``NHOM_CHO``."""
    if q["may"]:
        return "dang"
    if q["buoi_nay"][0]:
        return "da"
    if q["khong_nghe_luc"]:
        return "goi_lai"
    if co_buoi_truoc and not q["buoi_truoc"][0]:
        return "uu_tien"
    return "nhuong" if q["goi_nhieu"] else "lan_luot"


def nguoi_tiep_theo(ds: list[dict], so: int) -> list[dict]:
    """Gợi ý ``so`` người gọi tiếp cho các máy rảnh: đúng thứ tự nhóm chờ, đã có số người thân.
    ``ds`` xếp như ``Kho.theo_doi_buoi``."""
    return [q for q in ds if q["nhom"] in NHOM_CHO and q["so_nguoi_than"]][:so]


def mo_lai_duoc(buoi: dict, hom_nay: date) -> bool:
    return (hom_nay - date.fromisoformat(buoi["ngay"])).days <= NGAY_DUOC_MO_LAI
