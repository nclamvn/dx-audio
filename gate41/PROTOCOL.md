# DX-Core V4.1 · Điều kiện nghiệm thu JPEG

Khóa ngày 26/12/2026 trước khi chạy bộ mã trên hai nhóm. Giữ nguyên [DX-Core V4.0](https://github.com/nclamvn/dx-audio/commit/8e35e0010740fedb728212d793d35eb74e3cc0c0), kể cả bộ ghi số học dùng thử. Chỉ thêm mã trong gate41. Không chỉnh âm thanh.

## Giả thuyết

Các hệ số DCT cùng vị trí trong khối 8 × 8 kề nhau mang thông tin dự báo về độ thưa, độ lớn và dấu. Nếu truyền một biểu diễn khả nghịch của các hệ số theo ngữ cảnh đó, lợi ích phải còn lại sau khi tính mọi chi phí khôi phục chính xác luồng JPEG gốc. Thử JPEG baseline tuần tự 8 bit, một scan. Trường hợp ngoài phạm vi được báo riêng.

## Dữ liệu và chống chọn mẫu

- 24 PNG Kodak chuyển thành JPEG bằng Pillow 13.0.0 và libjpeg-turbo 3.2.0, chất lượng 85, 4:2:0, bảng Huffman mặc định. Mốc so sánh là JPEG vừa tạo.
- 15 JPEG nguyên trạng trong jpg/exif-org của ianare/exif-samples. Không chuẩn hóa metadata hay mã hóa lại. Chấm riêng và giữ nguyên mọi tệp.
- [Danh sách](panel.json) có SHA-256 4255db6e7e48be8aa579c1ef1709ab67268ecb0591b37728fa09227a964f962e. Kiểm tra mã trên mẫu tạo riêng trước. Khóa mã trước khi chấm cả hai nhóm. Không điều chỉnh tham số theo kết quả. Nếu có lỗi kỹ thuật, lưu lại lần chạy và công bố thay đổi.
- Từng tệp bắt đầu với mô hình mới. Không có từ điển huấn luyện, dữ liệu phụ bên ngoài hay chọn cấu hình tốt nhất sau khi xem kết quả. Tính theo tổng byte mỗi nhóm. Ghi cả ứng viên thực và phương án giữ nguyên nếu gói lớn hơn. Tệp bị bỏ qua tính đủ dung lượng gốc.

## Ba quyết định độc lập

1. **Kỹ thuật.** 39/39 khôi phục giống toàn bộ tệp qua tiến trình đọc riêng, SHA-256 và cmp. Ít nhất 90% số tệp mỗi nhóm phải đi qua đường mã hóa hệ số. Gói lỗi phát hiện qua kiểm tra toàn vẹn. Thử trường hợp biên, tệp ngoài phạm vi, kiểm tra UBSan và tái lập từ bản mã sạch.
2. **Giá trị phương pháp.** Mỗi nhóm giảm ít nhất 10% so với tổng JPEG gốc, thắng Zstandard mức 19 và nhỏ hơn ít nhất 1% so với chính bộ mã khi tắt toàn bộ đặc trưng khối kề. Tính cả tiêu đề, phần phụ và kiểm tra toàn vẹn. Giữ nguyên trường hợp không có lợi bên ngoài gói. Không dùng phần tiết kiệm của metadata làm bằng chứng cho hiệu quả của dự báo hệ số.
3. **Cạnh tranh.** So với libjxl 0.11.2 ở chế độ tái lập JPEG, effort 9. Chỉ xác nhận thắng nếu nhỏ hơn trên cả hai nhóm và mọi JPEG XL khôi phục được từng byte. Báo riêng lỗi công cụ hoặc tệp không hỗ trợ. Không suy rộng thành kỷ lục.

Đo CPU nén, giải nén một luồng và báo tách biệt với dung lượng. Chưa đặt rào cản tốc độ. Đây là hai nhóm thử trong phòng thí nghiệm, không đại diện cho toàn bộ JPEG.
