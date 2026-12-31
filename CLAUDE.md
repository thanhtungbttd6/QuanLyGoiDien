# CLAUDE.md – Hướng dẫn làm việc với mã nguồn

Đọc hết trước khi sửa mã. File này thay cho việc đọc lại toàn bộ mã.

## 1. Dự án là gì

Phần mềm **quản lý gọi điện thoại của chiến sĩ cấp Đại đội**, ứng dụng desktop (Windows chính) **chạy offline trên một
máy**. Số hoá cuốn sổ gọi điện: quản lý đơn vị, quân số, số điện thoại người thân; tổ chức **buổi gọi** mỗi tối (giờ đọc
báo, xem tin); ghi từng **cuộc gọi** với đồng hồ đếm ngược / bấm giờ; **thống kê** ngày / tuần / tháng (ai chưa gọi, gọi
ít, gọi nhiều, gọi cho ai, tổng thời gian).

- Yêu cầu: `docs/01-phan-tich-yeu-cau.md` (mục 0 là phạm vi đã chốt). Kiến trúc + hệ thiết kế: `docs/02-…`.
  Kế hoạch theo bước: `docs/03-ke-hoach.md` – **đánh dấu ✅ khi xong một bước**.
- Logic nghiệp vụ tham khảo phần mềm thăm thân **VisitMilitary** (đợt thăm ↔ buổi gọi, đăng ký dự kiến ↔ danh sách
  dự kiến) nhưng **bỏ Firebase / web / đồng bộ**. Khung mã theo **CheDoNgayTuan** (PySide6, SQLite, tên tiếng Việt).
- Chủ dự án giao việc **từng bước**; chỉ làm bước được yêu cầu, không làm trước bước sau.

## 2. RÀNG BUỘC BẮT BUỘC

1. **Không kết nối mạng**: không telemetry, không tự cập nhật, không tải phông / ảnh / script, không gọi API, không
   dịch vụ AI. Không dùng `QtNetwork`, `urllib`, `requests`, socket.
2. Tài nguyên (phông, biểu tượng) nằm trong `quanlygoidien/tai_nguyen`.
3. **Không thêm gói** gọi ra ngoài. Gói mới: ghim phiên bản trong `requirements.txt`, ghi lý do trong PR.
4. **Không đưa dữ liệu thật lên git**: `*.db`, `du-lieu/`, file Excel / Word xuất ra. Dữ liệu mẫu chỉ dùng tên giả
   ("Chiến sĩ B1-01") và số giả.
5. Giao diện, thông báo, tài liệu viết **tiếng Việt có dấu**. Trả lời chủ dự án bằng tiếng Việt.

## 3. Lệnh thường dùng

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m quanlygoidien                                # chạy (--du-lieu-mau: mở sổ mẫu; --bo-man-chao; --thu-kich-hoat)
python -m pytest -q                                    # kiểm thử (giao diện chạy offscreen)
python -m quanlygoidien.cong_cu.chup_giao_dien         # chụp mọi màn hình vào anh-giao-dien/
```

Máy Linux không màn hình (môi trường đám mây của Claude) có thể cần `apt-get install libegl1 libgl1 libxkbcommon0
libfontconfig1 libdbus-1-3` để import PySide6; đặt `QT_QPA_PLATFORM=offscreen`.

Dữ liệu ở `du-lieu/so-goi-dien.db` tại gốc dự án; biến `QLGD_THU_MUC_DU_LIEU` đổi thư mục (test dùng thư mục tạm).

## 4. Cấu trúc

| Thư mục / file | Vai trò | Phụ thuộc |
|---|---|---|
| `quanlygoidien/nghiep_vu` | `danh_muc.py` (mã ↔ nhãn), `thoi_gian.py`, `so_dien_thoai.py`, `bao_mat.py`, `van_ban.py` (`khoa_so_khop`, viết hoa họ tên), `don_vi.py` / `quan_nhan.py` (quy tắc, ValueError lời cho cán bộ), `thong_ke.py` (`danh_gia_goi`, ngưỡng), `nhap_lieu.py` (đọc Excel thông minh), `buoi_goi.py` (quy tắc buổi, `dong_ho`, `goi_nhieu`, `xep_nhom`, `NHOM_CHO`), `thong_ke_ky.py` (mọi phép gộp của màn Thống kê), `quan_tam.py` (dấu hiệu cần quan tâm). **Thuần Python, không I/O, không Qt.** | – |
| `quanlygoidien/du_lieu` | `csdl.py` lược đồ + nâng cấp; `Kho` (`kho.py`) = `KhoCoSo` + `KhoDonVi` + `KhoQuanNhan` + `KhoBuoiGoi` + `KhoThongKe` + `KhoLichSu` – **mọi câu SQL**; `excel.py` (đọc .xlsx, tạo biểu mẫu); `sao_luu.py`; `du_lieu_mau.py` (tên giả); `so_mau.py` (`mo_so("that" / "mau")`, dời ngày sổ mẫu) | nghiep_vu |
| `quanlygoidien/bao_cao` | `noi_dung.lap()` (số liệu → `BaoCao`), `mo_hinh.py`, `word.py`, `excel.py`, `xuat()` ghi file theo đuôi | du_lieu, nghiep_vu |
| `quanlygoidien/giao_dien` | `chu_de.py` (màu, phông, QSS), `bieu_tuong.py` (Lucide tô màu), `thanh_phan.py`, `hop_thoai.py` (`HopThoai`, `hoi_xac_nhan`, `bao_loi`), `hieu_ung.py` (`thong_bao`, `hien_dan`, `dem_so`), `am_thanh.py` (`phat`, `bao_het_gio`), `danh_sach_nguoi.py` (danh sách dài vẽ bằng delegate), `bieu_do.py` (`BieuDoCot`, `BieuDoNgang` tự vẽ), `cua_so_chinh.py` (màn chào + `PHAN_HE`), `man_hinh/*` | tất cả |
| `quanlygoidien/cong_cu` | Công cụ phát triển chạy bằng `python -m` | tất cả |
| `quanlygoidien/cau_hinh.py`, `ung_dung.py`, `kich_hoat.py` | Đường dẫn dữ liệu / tài nguyên (hỗ trợ PyInstaller); khởi động app, `PhienLamViec` (sổ đang mở, chuyển sổ); UUID của máy và hỏi license key | |
| `dong-goi.bat`, `cap-license.bat`, `chay.bat`, `cai-dat/` | Gọi `cong_cu/chuan_bi.py` → `dong_goi.py` / `cap_license.py` / phần mềm; kịch bản Inno Setup | |

Chiều phụ thuộc một hướng: `giao_dien → bao_cao → du_lieu → nghiep_vu`. **Giao diện không viết SQL**, chỉ gọi `Kho`.

Trạng thái phân hệ (bước 8 xong, chưa làm đăng nhập): màn chào, Tổng quan, Quân nhân (`quan_nhan.py`, `hop_thoai_quan_nhan.py`,
`nhap_excel.py`), Đơn vị (`don_vi.py`), Buổi gọi (`buoi_goi.py` danh sách + tạo buổi, `dieu_hanh.py` màn điều hành,
`nhom_goi.py` dòng danh sách theo nhóm, `tong_ket_buoi.py` buổi đã kết thúc, `hop_thoai_chon_goi.py` chọn người gọi,
`may_goi.py` thẻ máy + mặt đồng hồ, `hop_thoai_goi.py` cuộc đang gọi / đã ghi), Thống kê (`thong_ke.py`), `xuat_bao_cao.py` (hộp thoại dùng chung cho Thống kê và tổng kết buổi), Lịch sử
(`lich_su.py`), Cài đặt (`cai_dat.py`); `buoi_dang_chay.py`: thẻ cam báo buổi đang diễn ra, hộp thoại khi tắt phần mềm.

Sinh động: hỏi / báo bằng `hop_thoai.hoi_xac_nhan` / `bao_loi` (không dùng `QMessageBox`); kết quả bằng
`hieu_ung.thong_bao(w, kieu, tieu_de, noi_dung)` (tự phát âm thanh); thao tác gọn trên dòng bảng dùng `NutBieuTuong`.
Âm thanh chỉ phát trên Windows (`winsound`), `QLGD_TAT_AM_THANH=1` tắt khi kiểm thử.

## 5. Dữ liệu

- Bảng: `thong_tin`, `don_vi` (cây, `cha_id`), `quan_nhan`, `nguoi_than`, `buoi_goi`, `buoi_goi_du_kien`, `cuoc_goi`,
  `nguoi_dung`, `nhat_ky`. Chi tiết: `docs/02-kien-truc-va-giao-dien.md`.
- Ngày `YYYY-MM-DD`; thời điểm `YYYY-MM-DDTHH:MM:SS` (giờ máy); **thời lượng lưu bằng giây**. Tuần bắt đầu Thứ Hai.
- Số điện thoại lưu dạng chuẩn hoá (`so_dien_thoai.chuan_hoa`): chỉ chữ số, bắt đầu bằng 0.
- `cuoc_goi` lưu **bản chụp** tên / quan hệ / số người nghe, để sửa danh bạ không làm sai lịch sử.
  `buoi_goi_id` NULL = gọi ngoài buổi. "Đã được gọi" = `ket_qua` thuộc `KET_QUA_TINH_LA_DA_GOI`.
- **Chỉ chiến sĩ được tính vào gọi điện**: `quan_nhan.la_chien_si`, cũng là hàm SQL; câu đếm cuộc gọi lọc bằng
  `LA_CHIEN_SI` (`kho_co_so.py`), danh sách dùng `danh_sach_quan_nhan(chi_chien_si=True)`.
- Cài đặt lưu ở `thong_tin`: `can_bo_ghi_so`, `phut_toan_buoi`, `phut_moi_cuoc`, `nguong_chu_y`, `nguong_canh_bao`,
  `am_thanh`, `sao_luu_luc`, `bao_cao_*` (thể thức, thư mục lưu lần trước). `phut_moi_cuoc` áp cho mọi buổi tạo mới.
- Mã lưu CSDL là chuỗi không dấu ổn định (`da_goi`, `me`, `dem_nguoc`…); nhãn hiển thị lấy từ `danh_muc.py`.
  **Không đổi mã đã lưu.**
- Cuộc đang chạy = `ket_qua = 'dang_goi'` (không tính vào thống kê); đồng hồ luôn tính từ `bat_dau_luc`, không đếm trong
  bộ nhớ. "Buổi trước" = `Kho.buoi_truoc()` (buổi đã kết thúc gần nhất có cuộc gọi).
- Nhóm người trong buổi: `Kho.theo_doi_buoi` trả sẵn `nhom` (`dang`, `da` hoặc mã `NHOM_CHO`) và thứ tự nên gọi; giao diện
  không tự tính lại. Chỉ mở lại được buổi hôm nay / hôm qua (cuộc ghi thêm mang ngày giờ hiện tại).
- Đổi lược đồ: tăng `PHIEN_BAN_LUOC_DO`, viết bước nâng cấp trong `csdl._nang_cap()` (không xoá dữ liệu cũ), thêm test.
- Nhiều lệnh ghi liên quan: dùng `with kho.giao_dich() as kn:`.

- **Hai sổ**: `so-goi-dien.db` (thật), `so-mau.db` (mẫu, `kho.la_mau`). Không bao giờ chép dữ liệu giữa hai sổ. Sổ thật mới
  phải trống: không tự nạp gì vào đó.
- **License** (`nghiep_vu/ban_quyen.py`): chỉ bản đóng gói hỏi key. Khoá bí mật và sổ cấp key nằm ngoài mã nguồn, không đưa
  vào git, bản đóng gói hay nhật ký; `khoa_cong_khai.py` tự sinh khi đóng gói, không commit. Không đổi `_THONG_DIEP`
  (key đã cấp sẽ hỏng).

## 6. Quy ước mã

- Tên miền nghiệp vụ **tiếng Việt không dấu, snake_case** cho hàm / biến / cột (`quan_nhan`, `cuoc_goi`,
  `so_lieu_tong_quan`), **PascalCase** cho lớp (`ManHinhTongQuan`, `TheChiSo`). Docstring / chú thích tiếng Việt, ngắn.
- Enum Qt viết đủ dạng PySide6: `Qt.AlignmentFlag.AlignCenter`.
- File nên dưới ~400 dòng; tách khi vượt.

## 7. Giao diện – hệ thiết kế "Ngà & Cam"

Xem `docs/02-kien-truc-va-giao-dien.md`. Tóm tắt:
- Nền sáng; tỷ lệ màu **60 % ngà / trắng – 30 % xanh lá mạ dịu – 10 % cam**. Chỉ dùng màu trong `Mau` (`chu_de.py`),
  không viết mã màu tại chỗ.
- **Cam nhạt `CAM_NHAT`** cho mục đang chọn / ô đã tích; nền `CAM_NHAT_2` + biểu tượng cam khi rê chuột; nút chính màu
  `CAM` (mỗi màn tối đa một). Xanh lá mạ cho thanh điều hướng, tiêu đề bảng, chip thông tin, trạng thái "đã gọi".
  Hổ phách / đỏ chỉ cho cảnh báo.
- Phông: **Plus Jakarta Sans** cho mọi chữ; **Lora** chỉ cho tiêu đề trang và số lớn (`phong_tieu_de`). Lấy phông qua
  `phong()`, `phong_nhan()`, `phong_tieu_de()`; QSS không đặt `font-family` cho `*`,
  chỉ cho bảng / danh sách / ô chọn (Windows gán phông riêng). Chữ thường đậm vừa (Medium), ô bảng tạo bằng `o_bang()`.
- Biểu đồ: một màu xanh `XANH_BIEU_DO`, phần đang xem tô `CAM`, in trị số cạnh hình, chú giải khi rê chuột. Không ghép xanh
  lá với cam làm hai loại số liệu ngang hàng (người mù màu khó phân biệt), không vẽ hai trục.
- Giao diện gọn: một màn ít con số, ít biểu đồ; số liệu phụ để ở chú giải khi rê chuột. Xưng "đồng chí" khi đếm người.
- Bo góc 10 px (thẻ) / 8 px (nút, ô nhập), viền 1 px, gần như không đổ bóng.
- Biểu tượng: `bieu_tuong.icon(ten, mau)` / `anh(...)`, file SVG Lucide trong `tai_nguyen/bieu_tuong`. Thêm biểu tượng:
  chép từ gói npm `lucide-static` (`icons/<tên>.svg`), xoá dòng chú thích `@license`. Không dùng emoji làm biểu tượng.
- Dùng thành phần có sẵn: `nut()`, `NutDieuHuong`, `The`, `TheChiSo`, `TieuDeTrang`, `Chip`, `TrangThaiTrong`, `tao_bang()`.
- Màn hình mới: kế thừa `ManHinh`, cài `lam_moi()`, thêm dòng vào `PHAN_HE` trong `cua_so_chinh.py`.
- Lời trên giao diện viết cho cán bộ sử dụng, không dùng thuật ngữ kỹ thuật. Không ghi chú kiểu "chạy offline trên máy này". Chức vụ viết tắt giữ chữ thường (ct, bt, cs).
- Sau khi sửa giao diện: chạy `python -m quanlygoidien.cong_cu.chup_giao_dien` và **xem ảnh** trước khi báo xong.

## 8. Kiểm thử

- Logic `nghiep_vu` → `tests/test_nghiep_vu.py` (không cần CSDL / Qt).
- `du_lieu` / `bao_cao` → test với fixture `kho` (SQLite tạm).
- `tests/test_giao_dien.py` mở mọi màn hình offscreen – phải luôn qua.
- Không tắt / bỏ qua test để cho qua CI.

## 9. Quy trình làm việc

- Mỗi bước trong kế hoạch là một nhánh + một PR nhỏ; không push thẳng nhánh chính.
- Sau khi sửa: chạy `pytest`, chụp giao diện nếu có đổi giao diện, cập nhật bảng ở mục 4 và `docs/03-ke-hoach.md`.
- Quyết định lớn (đổi công nghệ, đổi lược đồ đáng kể, thêm kết nối mạng) phải hỏi chủ dự án trước.
