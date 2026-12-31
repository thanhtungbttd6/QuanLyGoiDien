# 02. Kiến trúc và thiết kế giao diện

## 1. Kiến trúc

Python 3.11+ · PySide6 (Qt 6) · SQLite. Một máy, một file dữ liệu `du-lieu/so-goi-dien.db` (sổ mẫu để trưng bày là file riêng `so-mau.db`).
Cấu trúc theo dự án CheDoNgayTuan (đã chạy ổn, cùng kiểu ứng dụng desktop offline):

```
quanlygoidien/
├── nghiep_vu/     thuần Python: danh mục mã ↔ nhãn, thời gian, số điện thoại, mật khẩu, (bước 4) thống kê
├── du_lieu/       csdl.py (lược đồ + nâng cấp), kho.py (mọi truy vấn), (bước 2) du_lieu_mau.py
├── bao_cao/       nội dung báo cáo → Word / Excel
├── giao_dien/     chu_de.py, bieu_tuong.py, thanh_phan.py, cua_so_chinh.py, man_hinh/*
├── cong_cu/       công cụ phát triển (chup_giao_dien)
└── tai_nguyen/    phông chữ, biểu tượng nhúng
```

Chiều phụ thuộc một hướng: `giao_dien → bao_cao → du_lieu → nghiep_vu`. Giao diện không viết SQL.

### Lược đồ dữ liệu (phiên bản 2)

| Bảng | Vai trò |
|---|---|
| `thong_tin` | Khoá – giá trị: tên đơn vị, cài đặt, phiên bản lược đồ |
| `don_vi` | Cây đơn vị (`cap`: dai_doi / trung_doi / tieu_doi / bo_phan, `cha_id`) |
| `quan_nhan` | Hồ sơ quân nhân, trạng thái |
| `nguoi_than` | Danh bạ người thân: quan hệ, số (chuẩn hoá), liên hệ chính; duy nhất theo (quân nhân, số) |
| `buoi_goi` | Buổi gọi: ngày, giờ, thời lượng cho phép, số máy, trạng thái, thời điểm mở / đóng thực tế |
| `buoi_goi_du_kien` | Danh sách chiến sĩ dự kiến gọi trong buổi |
| `cuoc_goi` | Một dòng sổ: máy số mấy, chiến sĩ, người nghe (bản chụp tên / quan hệ / số), bắt đầu, kết thúc, thời lượng, chế độ đếm, kết quả, ghi chú |
| `nguoi_dung` | Tài khoản cán bộ (bước 5) |
| `nhat_ky` | Nhật ký sửa / xoá |

Quy ước: ngày `YYYY-MM-DD`, thời điểm `YYYY-MM-DDTHH:MM:SS` giờ máy, thời lượng tính **giây**.
`cuoc_goi.buoi_goi_id` để trống = gọi ngoài buổi. "Đã được gọi" = `ket_qua = 'da_goi'`.
Đổi lược đồ: tăng `PHIEN_BAN_LUOC_DO`, viết bước nâng cấp trong `csdl._nang_cap()`, không xoá dữ liệu cũ.

## 2. Hệ thiết kế "Ngà & Cam"

Mục tiêu: sáng, ấm, mềm mại như giao diện Claude; dễ nhìn khi dùng lâu; không giống phần mềm văn phòng đại trà.

### Màu – tỷ lệ 60 / 30 / 10

| Vai trò | Màu | Dùng cho |
|---|---|---|
| 60 % nền trung tính | Ngà `#FAF9F5`, trắng `#FFFFFF`, viền `#E8E4DA`, chữ than `#1F1E1B`, chữ phụ `#6B675F` | Nền cửa sổ, thẻ, bảng, chữ |
| 30 % xanh lá mạ dịu | Nhạt `#E7F0EA`, vừa `#CFE2D6`, đậm `#4E8467` / `#3B6A52` | Thanh điều hướng, tiêu đề bảng, chip thông tin, trạng thái "đã gọi", nút phụ |
| 10 % cam đất | Cam `#D97757`, đậm `#B85C3E`, **cam nhạt `#FBE6DA`** | Mục đang chọn / ô đã tích (cam nhạt), nút chính, ô đang nhập, đồng hồ đếm |
| Cảnh báo (ít dùng) | Hổ phách `#B7791F` / `#FBF0D9`, đỏ `#C2493D` / `#FBE7E4` | Chưa được gọi lâu ngày, hết giờ, lỗi |

Rê chuột: nền cam rất nhạt `#FDF2EC`, biểu tượng chuyển cam. Đang chọn / đã tích: nền cam nhạt, viền hoặc vạch cam.

### Chữ

- **Plus Jakarta Sans** (OFL) – toàn bộ chữ giao diện: hiện đại, nét tròn mềm, đủ dấu tiếng Việt, ít gặp trong phần mềm văn phòng.
- **Lora** (OFL) – tiêu đề trang và số lớn trên thẻ chỉ số: nét có chân ấm áp, giống cách Claude dùng chữ có chân cho tiêu đề.
- Nhúng trong `tai_nguyen/phong_chu` (bản tĩnh chính thức của tác giả), không cần cài vào máy.

### Hình khối và biểu tượng

- Bo góc 10 px (thẻ), 8 px (nút, ô nhập); viền 1 px; gần như không đổ bóng.
- Biểu tượng nét **Lucide** (giấy phép ISC), tô màu lúc chạy qua `bieu_tuong.icon(ten, mau)`.
- Khoảng thở rộng: lề trang 40 px, khoảng cách thẻ 16 px.

### Thành phần có sẵn (`thanh_phan.py`)

| Thành phần | Dùng khi |
|---|---|
| `nut(chu, kieu, bieu_tuong)` | Nút: `chinh` (cam, mỗi màn tối đa một), `phu` (xanh), `nhe` (không viền), mặc định (trắng viền) |
| `NutDieuHuong` | Mục thanh điều hướng (tự vẽ, có trạng thái rê / chọn) |
| `The` | Thẻ trắng có tiêu đề |
| `TheChiSo` | Thẻ số liệu: chip biểu tượng màu + nhãn + số lớn + dòng phụ |
| `TieuDeTrang` | Tiêu đề trang (Lora) + mô tả + vùng nút |
| `Chip` | Nhãn trạng thái bo tròn |
| `TrangThaiTrong` | Khối "chưa có dữ liệu" |
| `tao_bang(cot)` | Bảng chuẩn: không kẻ ô, chọn cả dòng, tiêu đề cột nền xanh nhạt |

Bố cục cửa sổ: thanh điều hướng 248 px bên trái (xanh lá mạ nhạt) · vùng màn hình bên phải (nền ngà).
Màn hình mới: kế thừa `ManHinh`, cài `lam_moi()`, thêm một dòng vào `PHAN_HE` trong `cua_so_chinh.py`.
