# 01. Phân tích yêu cầu

## 0. Phạm vi đã thống nhất (23/12/2026)

Chủ nhiệm dự án chốt:

- **Một máy tính / laptop, chạy offline độc lập.** Không máy chủ, không Firebase, không Internet.
  Dữ liệu nằm trong một file SQLite trên máy đó.
- Ứng dụng **desktop** (Windows là nền tảng chính), giao diện **nền sáng**.
- Chức năng:
  1. Quản lý **đơn vị** (đại đội, trung đội, tiểu đội) và **quân số**.
  2. Quản lý **số điện thoại người thân** của từng chiến sĩ.
  3. Quản lý **buổi gọi (đợt gọi)**: các tối, trong giờ đọc báo, xem tin, đơn vị tổ chức cho chiến sĩ gọi về nhà.
     Cán bộ tạo buổi gọi, tạo thông tin từng cuộc gọi, dùng **đồng hồ đếm ngược** (có thời lượng cho phép)
     hoặc **bấm giờ** (đếm thời gian gọi).
  4. **Thống kê** từ dữ liệu đó theo ngày, tuần (và tháng): ai chưa được gọi, ai gọi ít, ai gọi nhiều,
     gọi cho ai nhiều, tổng thời gian gọi trong tuần…
- Logic tương tự phần mềm **quản lý thăm thân** đã làm (repo VisitMilitary), chỉ khác chức năng sử dụng và chạy
  offline thay vì liên kết Firebase.

Phần "phân tích tư tưởng" trong bản phân tích đầu (21/12) **chưa nằm trong phạm vi hiện tại**; lược đồ dữ liệu vẫn
để chỗ ghi chú mỗi cuộc gọi, có thể mở rộng sau.

## 1. Cuốn sổ giấy hiện nay → phần mềm

| Trên sổ giấy | Trong phần mềm |
|---|---|
| Ngày, buổi tối tổ chức gọi | `buoi_goi`: tên, ngày, giờ dự kiến, địa điểm, cán bộ phụ trách, thời lượng cho phép mỗi cuộc |
| Họ tên chiến sĩ, đơn vị | `quan_nhan` gắn `don_vi` |
| Gọi cho ai, số máy | `nguoi_than` (danh bạ) + bản chụp tên / quan hệ / số trong `cuoc_goi` |
| Giờ bắt đầu, kết thúc, bao lâu | `cuoc_goi.bat_dau_luc`, `ket_thuc_luc`, `thoi_luong` (giây) – lấy từ đồng hồ trên màn hình |
| Ghi chú, cán bộ ký | `cuoc_goi.ghi_chu`, `nguoi_ghi` |
| Lật sổ đếm ai chưa gọi | Thống kê tự động |

## 2. Đối chiếu với phần mềm thăm thân (VisitMilitary)

| VisitMilitary | Phần mềm gọi điện | Ghi chú |
|---|---|---|
| `units`, `sub_units` (đại đội, trung đội, tiểu đội hoả lực trực thuộc) | `don_vi` dạng cây (`cha_id`) | Gộp hai bảng thành một cây, tiểu đội hoả lực là tiểu đội có cha là đại đội |
| `soldiers` (họ tên, cấp bậc, chức vụ, quê quán, trạng thái) | `quan_nhan` | Giữ trạng thái đang công tác / đã chuyển / đã ra quân |
| Biểu mẫu Excel nhập chiến sĩ (STT, Họ và tên, Cấp bậc, Chức vụ, Quê quán) | Giữ nguyên biểu mẫu, thêm cột Đơn vị, SĐT người thân | Bước 2 |
| `visit_events` (đợt thăm: draft / open / closed) | `buoi_goi` (kế hoạch / đang diễn ra / đã kết thúc) | |
| `visit_pre_registrations` (đăng ký dự kiến theo trung đội) | `buoi_goi_du_kien` (danh sách dự kiến gọi) | |
| `registrations` (đăng ký thực tế qua QR / Firebase) | `cuoc_goi` (ghi trực tiếp trên máy) | Bỏ Firebase, bỏ đồng bộ |
| Tổng hợp dự kiến – thực tế theo đơn vị | Thống kê theo đơn vị, ngày / tuần / tháng | Bước 4 |
| Web FastAPI + đăng nhập nhiều cán bộ | Desktop PySide6, một máy | Đăng nhập đơn giản ở bước 5 |

## 3. Chức năng chi tiết

### 3.1 Đơn vị và quân nhân (bước 2)
- Cây đơn vị: đại đội → trung đội / bộ phận → tiểu đội; tiểu đội hoả lực trực thuộc đại đội.
- Hồ sơ quân nhân: họ tên, cấp bậc, chức vụ (viết tắt: ct, bt, at, cs…), đơn vị, ngày nhập ngũ, quê quán, trạng thái.
- Nhập danh sách từ Excel theo biểu mẫu; tìm kiếm, lọc theo đơn vị.
- Danh bạ người thân: họ tên, quan hệ (bố, mẹ, vợ, người yêu…), số điện thoại (chuẩn hoá, kiểm tra hợp lệ,
  không trùng trong cùng chiến sĩ), đánh dấu liên hệ chính.

### 3.2 Buổi gọi và ghi cuộc gọi (bước 3)
- Tạo buổi gọi: tên (mặc định "Tối Thứ Ba 22/12"), ngày, giờ, địa điểm, cán bộ phụ trách, thời lượng cho phép.
- Danh sách dự kiến: chọn chiến sĩ, gợi ý ưu tiên người lâu chưa được gọi.
- Màn hình điều hành buổi gọi: chọn chiến sĩ → chọn người thân (hoặc nhập số mới) → **Bắt đầu**:
  - Đếm ngược từ thời lượng cho phép, đổi màu khi còn 1 phút, báo hiệu khi hết giờ (vẫn cho gọi tiếp, ghi quá giờ).
  - Hoặc bấm giờ đếm xuôi.
  - **Kết thúc** → lưu thời lượng thật; chọn kết quả (đã gọi / không nghe máy / không liên lạc được), ghi chú.
- Ghi cuộc gọi ngoài buổi (đột xuất).
- Sửa / huỷ cuộc gọi ghi nhầm, có nhật ký.

### 3.3 Lịch sử và thống kê (bước 4)
- Lịch sử: lọc theo ngày, đơn vị, chiến sĩ, người nghe, buổi gọi.
- Theo kỳ ngày / tuần (Thứ Hai – Chủ nhật) / tháng:
  - Ai **chưa được gọi** trong kỳ; mỗi người **bao nhiêu ngày chưa gọi**.
  - Ai **gọi ít**, ai **gọi nhiều** (số cuộc, tổng thời gian) – ngưỡng đặt trong Cài đặt.
  - **Gọi cho ai nhiều**: theo quan hệ (bố, mẹ, người yêu…) và theo số điện thoại.
  - Tổng **thời gian gọi** của đơn vị và từng chiến sĩ trong tuần; trung bình mỗi cuộc.
  - So sánh giữa các đơn vị.
- Màn Tổng quan: số liệu tuần hiện tại, buổi gọi gần đây, danh sách cần chú ý.

### 3.4 Báo cáo, cài đặt, an toàn dữ liệu (bước 5)
- Xuất Excel / Word: sổ gọi điện theo kỳ, thống kê tuần / tháng (dùng lại bộ xuất của CheDoNgayTuan).
- Cài đặt: tên đơn vị, thời lượng mặc định, ngưỡng "lâu chưa gọi", "gọi ít / nhiều".
- Sao lưu / khôi phục file dữ liệu; đăng nhập bằng mật khẩu (băm PBKDF2).

## 4. Câu hỏi còn mở

1. Ngưỡng "gọi ít / gọi nhiều" tính theo số cuộc hay tổng phút mỗi tuần? (Đề xuất: theo số cuộc, có cột phút.)
2. Thời lượng cho phép mặc định mỗi cuộc (đề xuất 5 phút) và có giới hạn số cuộc / người / buổi không?
3. Chiến sĩ gọi bằng máy của đơn vị hay điện thoại cá nhân được phát? (Ảnh hưởng việc có ghi "máy dùng" không.)
4. Có biểu mẫu sổ / báo cáo đơn vị đang dùng không, để xuất đúng mẫu?
