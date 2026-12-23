# 03. Kế hoạch thực hiện

Mỗi bước là một pull request chạy được ngay. Đánh dấu ✅ khi xong.

| Bước | Nội dung | Trạng thái |
|---|---|---|
| 1 | **Nền tảng**: README, CLAUDE.md, tài liệu; lược đồ CSDL; hệ thiết kế "Ngà & Cam", phông chữ, biểu tượng; cửa sổ chính với 7 phân hệ; màn Tổng quan khung; kiểm thử, công cụ chụp giao diện | ✅ |
| 2 | **Đơn vị & quân nhân**: cây đơn vị, hồ sơ quân nhân, danh bạ người thân, nhập Excel theo biểu mẫu, dữ liệu mẫu tên giả (`--du-lieu-mau`) | ⬜ |
| 3 | **Buổi gọi**: tạo / mở / đóng buổi gọi, danh sách dự kiến, màn điều hành ghi cuộc gọi với đồng hồ đếm ngược / bấm giờ, gọi ngoài buổi | ⬜ |
| 4 | **Lịch sử & thống kê**: tra cứu lịch sử; thống kê ngày / tuần / tháng (chưa gọi, gọi ít / nhiều, gọi cho ai, thời gian); biểu đồ; Tổng quan đầy đủ | ⬜ |
| 5 | **Báo cáo & cài đặt**: xuất Excel / Word, cài đặt ngưỡng, sao lưu / khôi phục, đăng nhập | ⬜ |
| 6 | **Đóng gói**: file .exe (PyInstaller) qua GitHub Actions, hướng dẫn sử dụng | ⬜ |

## Tận dụng từ dự án cũ

| Nguồn | Phần | Dùng ở bước |
|---|---|---|
| CheDoNgayTuan | Khung gói Python, `cau_hinh.py`, `csdl.py` nâng cấp lược đồ, `bao_mat.py`, pytest offscreen, `chup_giao_dien` | 1 (đã dùng) |
| CheDoNgayTuan | `bao_cao/` (mô hình văn bản hành chính → Excel / Word), `cong_cu/dong_goi_demo.py`, workflow đóng gói | 5, 6 |
| VisitMilitary | Mô hình tổ chức đại đội / trung đội / tiểu đội hoả lực, quy tắc quản lý chiến sĩ, biểu mẫu Excel nhập danh sách | 2 |
| VisitMilitary | Vòng đời đợt thăm → buổi gọi, đăng ký dự kiến → danh sách dự kiến, tổng hợp theo đơn vị | 3, 4 |
