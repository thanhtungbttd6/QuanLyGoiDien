"""License key theo UUID: chữ ký đúng chuẩn, key chỉ dùng cho một máy, bản đóng gói hỏi key một lần."""

import hashlib

import pytest

from quanlygoidien import kich_hoat
from quanlygoidien.cong_cu import cap_license as cap
from quanlygoidien.nghiep_vu import ban_quyen as bq

UUID = "4C4C4544-0051-3510-8052-B4C04F4A3732"
MAY_KHAC = "4C4C4544-0051-3510-8052-B4C04F4A3733"
BI_MAT = hashlib.sha256(b"khoa thu").digest()


@pytest.mark.parametrize("bi_mat, cong_khai, noi_dung, chu_ky", [       # RFC 8032 mục 7.1, trường hợp 1 và 2
    ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
     "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24"
     "655141438e7a100b"),
    ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
     "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aee"
     "b00d291612bb0c00"),
])
def test_chu_ky_dung_chuan(bi_mat, cong_khai, noi_dung, chu_ky):
    bi_mat, noi_dung, chu_ky = map(bytes.fromhex, (bi_mat, noi_dung, chu_ky))
    assert cap.khoa_cong_khai(bi_mat).hex() == cong_khai
    assert cap.ky(bi_mat, noi_dung) == chu_ky
    assert bq.kiem_tra_chu_ky(bytes.fromhex(cong_khai), noi_dung, chu_ky)
    assert not bq.kiem_tra_chu_ky(bytes.fromhex(cong_khai), noi_dung + b"x", chu_ky)


def test_key_chi_dung_cho_mot_may():
    khoa = cap.khoa_cong_khai(BI_MAT)
    key = cap.tao_key(BI_MAT, f" {UUID.lower()} ")
    assert bq.hop_le(key, UUID, khoa) and bq.hop_le(key.replace("-", " ").lower() + "\n", UUID, khoa)
    assert not bq.hop_le(key, MAY_KHAC, khoa) and not bq.hop_le(key, "", khoa)
    assert not bq.hop_le(key, UUID, b"")                    # bản đóng gói thiếu khoá công khai
    assert not bq.hop_le(key, UUID, cap.khoa_cong_khai(b"x" * 32))
    for hong in ("", "ABC", key[:-3], "7" * bq.DO_DAI_KEY, ("B" if key[0] == "A" else "A") + key[1:]):
        assert not bq.hop_le(hong, UUID, khoa)
    with pytest.raises(ValueError):
        cap.tao_key(BI_MAT, "không phải uuid")


def test_khoa_bi_mat_sinh_mot_lan_ngoai_ma_nguon(tmp_path):
    bi_mat = cap.nap_khoa(tmp_path)
    assert cap.nap_khoa(tmp_path) == bi_mat and len(bi_mat) == 32
    assert cap.FILE_CONG_KHAI.parents[1] not in cap.thu_muc_ung_dung("x").parents


def test_uuid_tu_bang_smbios():
    du_lieu = bytes.fromhex("44454c4c510010358052b4c04f4a3732")
    khoi_khac = bytes([0, 24]) + bytes(22) + b"BIOS\0\0"
    dau = bytes([1, 27, 0, 1, 1, 2, 3, 4])
    assert kich_hoat._uuid_smbios(bytes(8) + khoi_khac + dau + du_lieu + bytes(3) + b"Dell\0May\0\0") == UUID
    assert kich_hoat._uuid_smbios(bytes(8) + khoi_khac + dau + b"\xff" * 16 + bytes(3) + b"\0\0") == ""
    assert kich_hoat._uuid_smbios(b"") == ""


def test_hoi_key_mot_lan(kho, tmp_path, monkeypatch):
    from quanlygoidien.ung_dung import tao_app
    tao_app(["kiem-thu"])
    from quanlygoidien.giao_dien.man_hinh.nhap_license import CuaSoKichHoat
    monkeypatch.setattr(kich_hoat, "uuid_may", lambda: UUID)
    monkeypatch.setattr(kich_hoat, "khoa_cong_khai", lambda: cap.khoa_cong_khai(BI_MAT))
    da_mo = []

    def dung(w):
        da_mo.append(w)
        w.o_key.setPlainText(cap.tao_key(BI_MAT, MAY_KHAC))
        w.b_kich_hoat.click()
        assert not w.da_kich_hoat and "không đúng" in w.n_loi.text()
        file = tmp_path / "gui-khach.key"
        file.write_text(cap.tao_key(BI_MAT, UUID), encoding="utf-8")
        w.nap_file(file)
        return w.da_kich_hoat

    monkeypatch.setattr(CuaSoKichHoat, "chay", dung)
    assert kich_hoat.duoc_phep_chay() and kich_hoat.duoc_phep_chay() and len(da_mo) == 1
    # chép cả thư mục dữ liệu sang máy khác thì phải nhập key lại
    monkeypatch.setattr(kich_hoat, "uuid_may", lambda: MAY_KHAC)
    monkeypatch.setattr(CuaSoKichHoat, "chay", lambda w: False)
    assert not kich_hoat.duoc_phep_chay()


def test_cua_so_cap_license(tmp_path):
    from quanlygoidien.ung_dung import tao_app
    tao_app(["kiem-thu"])
    w = cap.tao_cua_so(tmp_path, BI_MAT)
    w.o_uuid.setText("sai")
    w.b_tao.click()
    assert not w.o_key.toPlainText() and "chưa đúng mẫu" in w.trang_thai.text()
    w.o_uuid.setText(UUID)
    w.o_khach.setText("Đại đội 5")
    w.b_tao.click()
    assert bq.hop_le(w.o_key.toPlainText(), UUID, cap.khoa_cong_khai(BI_MAT))
    assert "Đại đội 5" in (tmp_path / cap.FILE_SO).read_text(encoding="utf-8-sig")
