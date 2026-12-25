# Kiểm tra chéo và giới hạn

## Bảo toàn tệp

Các gói đã tạo đều được đọc bằng tiến trình riêng. Chỉ sau khi tệp đầu ra trùng mã băm SHA-256 trong danh sách và vượt qua cmp thì bảng mới ghi cmp bằng 0. Giá trị −1 biểu thị trình nén từ chối tệp trước khi có gói. Hai trường hợp đó chỉ xảy ra với JPEG XL và được ghi nguyên dung lượng JPEG vào cột kept. Cả hai cùng báo lỗi hồ sơ màu ICC trong libjxl. Không đổi metadata để ép phần mềm chấp nhận.

- 0611 có tên n03871628_packet.JPEG.
- 0877 có tên n03887697_paper_towel.JPEG.

Cả 1.000 tệp DXJB đều đi qua chế độ 2. Bản thử lưu mã DXJB, chiều dài, phần phụ, dữ liệu hệ số, SHA-256 và CRC32. Không tệp nào cần chế độ chép nguyên. Trình đọc cũ và mới dùng định danh khác nhau.

## Kiểm tra kỹ thuật

Dùng [bộ thử tạo riêng](../gate41/check.py) trên bản tối ưu và bản UBSan. Mỗi bản hoàn thành 18 vòng ghi và đọc, từ chối 72 gói hỏng mà không xuất tệp phục hồi lỗi. Gồm ảnh xám, ba cấu hình lấy mẫu màu, JPEG progressive được giữ nguyên, ảnh nhỏ, bảng tối ưu, dấu khởi động lại, bình luận và dữ liệu cuối tệp. Các dạng hỏng gồm cắt ngắn, nối dài, sửa chữ ký định dạng và sửa mã băm rồi tính lại CRC.

Lấy lại commit ab1ef7c116f3d24d540432beb75b92db60e43800 từ GitHub, biên dịch riêng trong thư mục sạch và xác minh cùng SHA-256 của chương trình DXJB là 3d342f20a453c6d6a174a09502242ca66376a1641c8bb955d8858bc1937a0a3b trong cùng môi trường. Kiểm tra lại 100 ảnh cách đều từ 0005 đến 0995 trên cả nguồn V4.1 lẫn V4.1b, so từng byte sau giải nén và yêu cầu mã băm gói V4.1b trùng lần chạy chính. Chưa có đánh giá liên nền tảng.

## Giới hạn của mẫu

Bộ thử được tách khỏi ảnh phát triển theo tệp và ảnh thu nhỏ. Kiểm tra gần trùng không thể bảo đảm khác biệt ngữ nghĩa. Khoảng kích thước từ 2.736 đến 723.977 byte. Có 11 ảnh xám. Tập này chưa kiểm định hiệu quả nén JPEG progressive, ảnh điện thoại nhiều megapixel, JPEG có cấu trúc hiếm hay dữ liệu không tin cậy.

Các phép phân nhóm theo dung lượng, chạy lại V4.1 và đo một tiến trình trên 100 tệp là phân tích sau nghiệm thu. Chúng không tham gia việc chọn mô hình. Nếu dùng kết quả này để thiết kế phiên bản mới, cần khóa một tập khác trước lần nghiệm thu tiếp theo.
