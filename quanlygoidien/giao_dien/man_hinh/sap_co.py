"""Các phân hệ chưa làm – mỗi lớp nói rõ bước thực hiện và chức năng dự kiến (xem ``docs/03-ke-hoach.md``)."""

from __future__ import annotations

from quanlygoidien.giao_dien.man_hinh.co_so import ManHinhSapCo


class ManHinhBuoiGoi(ManHinhSapCo):
    TIEU_DE = "Buổi gọi"
    MO_TA = "Tổ chức cho chiến sĩ gọi về nhà trong giờ đọc báo, xem tin buổi tối."
    BUOC = 3
    BIEU_TUONG = "phone-call"
    CHUC_NANG = [
        "Tạo buổi gọi: ngày, giờ, địa điểm, cán bộ phụ trách, thời lượng cho phép mỗi cuộc.",
        "Lập danh sách chiến sĩ dự kiến gọi, ưu tiên người lâu chưa được gọi.",
        "Ghi cuộc gọi: chọn chiến sĩ, chọn người thân trong danh bạ (hoặc số mới).",
        "Đồng hồ đếm ngược hoặc bấm giờ, báo khi hết thời lượng; ghi kết quả và ghi chú.",
        "Ghi cuộc gọi ngoài buổi (đột xuất).",
    ]


class ManHinhLichSu(ManHinhSapCo):
    TIEU_DE = "Lịch sử cuộc gọi"
    MO_TA = "Tra cứu mọi cuộc gọi đã ghi trong sổ."
    BUOC = 4
    BIEU_TUONG = "history"
    CHUC_NANG = [
        "Lọc theo ngày, đơn vị, chiến sĩ, người nghe, buổi gọi.",
        "Lịch sử từng chiến sĩ: gọi cho ai, lúc nào, bao lâu, lần gần nhất cách đây bao nhiêu ngày.",
        "Sửa / huỷ cuộc gọi ghi nhầm (có nhật ký).",
    ]


class ManHinhThongKe(ManHinhSapCo):
    TIEU_DE = "Thống kê"
    MO_TA = "Số liệu gọi điện theo ngày, tuần, tháng."
    BUOC = 4
    BIEU_TUONG = "chart-column"
    CHUC_NANG = [
        "Ai chưa được gọi trong ngày / tuần / tháng; bao nhiêu ngày chưa gọi.",
        "Ai gọi ít, ai gọi nhiều; số cuộc và tổng thời gian gọi mỗi tuần.",
        "Gọi cho ai nhiều nhất (theo quan hệ, theo số điện thoại).",
        "So sánh giữa các đơn vị; biểu đồ diễn biến theo tuần.",
    ]


class ManHinhCaiDat(ManHinhSapCo):
    TIEU_DE = "Cài đặt"
    MO_TA = "Thông tin đơn vị, quy định gọi điện, sao lưu dữ liệu."
    BUOC = 5
    BIEU_TUONG = "settings"
    CHUC_NANG = [
        "Tên đơn vị, cán bộ phụ trách, thời lượng mặc định mỗi cuộc gọi.",
        "Ngưỡng thống kê: bao nhiêu ngày chưa gọi thì cần chú ý; thế nào là gọi ít / nhiều.",
        "Sao lưu và khôi phục dữ liệu; tài khoản đăng nhập.",
        "Xuất báo cáo Excel / Word.",
    ]
