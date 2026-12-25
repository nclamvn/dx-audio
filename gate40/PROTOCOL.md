# Gate V4.0 · Hợp đồng nghiệm thu DX-Core

Khóa ngày 26/12/2026. Điểm xuất phát là commit `653f0eb84e2f8401a9e618441412e47fcd9a5fc5`. Dừng nghiên cứu âm thanh tại V3.6. V3.3 cấu hình 44 vẫn là mốc tạo tệp thực. V3.6 là phép ước lượng. Không chỉnh mô hình âm thanh, không triển khai V3.7. Giữ nguyên nguồn và số liệu tới hết gate36.

## Giả thuyết

Có thể tách phép đánh số khả nghịch quanh giá trị tham chiếu, mô hình xác suất, phép gộp dự báo và quyết định sau chi phí khỏi cấu trúc định dạng. Đầu nối chịu trách nhiệm tạo ngữ cảnh từ tiền tố đã biết. Lõi nhận mô tả riêng với giá trị quan sát, cập nhật sau dự báo và khởi tạo trạng thái riêng cho từng tệp.

## Điều kiện bắt buộc

1. Biên dịch và chạy kiểm thử C++17 từ riêng thư mục core. Không có phụ thuộc vào dự án âm thanh trong lõi. Kiểm tra phép đảo hạng, xác suất, khởi tạo lại, đầu vào sai và trường hợp lợi ích không đủ bù chi phí. Kiểm tra cả với UBSan.
2. Dùng bộ 18 tệp CC0 đã khóa ở V3.5. Giải nén lại các kho V3.3 bằng trình quan sát V3.6. Đối chiếu toàn bộ byte, SHA-256, 18 dấu vết và observed.json. Không tạo kho âm thanh mới.
3. Đầu nối V3.6 chỉ được dùng bộ tạo đặc trưng đã khóa. Chạy bộ tính mới độc lập với bảng điểm gốc. So sánh đủ 18 × 32 dòng kể cả trường rỗng. Khóa định danh, thứ tự, số ký hiệu và số nhóm tuyệt đối. Sai số mỗi ô thực tối đa 0,000001 bit. Sai số ròng mỗi tệp và mỗi nhóm tối đa 0,01 bit. Báo riêng kết quả so sánh từng byte CSV. Một sai lệch vượt ngưỡng làm trượt toàn Gate.
4. Thử đầu nối thứ hai bằng góc tuần hoàn mô phỏng 8 bit và đối chứng byte giả ngẫu nhiên. Mỗi chuỗi 16.384 phần tử. Mốc 8 bit mỗi ký hiệu và phí 128 bit mỗi chuỗi. Kết quả trực tuyến phải trùng với phần nhân quả của phép kiểm toán. Chọn thử nén khi lợi ròng dương trên chuỗi tăng đều từng 3 đơn vị theo modulo 256. Giữ nguyên đối chứng sinh bằng xorshift32 với hạt 1. Cấm dùng cận hậu nghiệm để chọn.
5. Chạy lại từ cây nguồn sạch. Lưu mã, tiêu chí, lệnh chạy và bằng chứng. Loại tệp nhạc, kho nén, dấu vết và tệp thực thi khỏi Git.

Gate này chỉ xác nhận kiến trúc và tính tương thích của bộ đo. Mọi kết luận về JPEG, video, dữ liệu thực khác và hiệu suất bộ nén mới cần phép thử riêng.
