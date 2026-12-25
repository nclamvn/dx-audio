# Gate V4.1b · Nghiệm thu độc lập cho JPEG

Khóa ngày 26/12/2026 trên mốc 8433736d966e4834702f6fdd6534f7f26e091095. Chỉ thêm gate41b. Giữ 39 ảnh V4.1 làm tập phát triển. Không dùng kết quả của tập mới để lựa chọn mô hình hay tham số. Có thể chạy bộ đối chứng trong lúc phát triển, chỉ đọc tiến độ và lỗi kỹ thuật trước khi khóa bộ mã.

## Dữ liệu

[panel.py](panel.py) lấy đủ 500 ảnh từ BSDS500/data/images và 500 ảnh trong 1.000 lớp ImageNet mẫu. Xếp lớp bằng SHA-256 của DXJ41b/ ghép với tên tệp, lấy thứ tự tăng dần. Giữ nguyên JPEG, không loại vì khó nén. Kiểm tra trùng byte, trùng pixel trong bộ thử và lọc khoảng cách băm chênh sáng tối đa 12/256 bit với tập cũ. Không có trường hợp phải loại. Tổng 93.256.242 byte. Khóa SHA-256 của panel.csv là 80550cfe6a4c3f7d4a0ee0c6c9e226fd49545e6338a9d5257056afcf891e8bab. Các nguồn và commit có trong mã. Chỉ công bố bảng số liệu.

## Năm tiêu chí bắt buộc

1. Đủ 1.000 JPEG mới, công bố riêng từng nhóm, không thay mẫu sau khi chấm.
2. Đối chiếu cả Lepton của Dropbox ở chế độ một luồng và Google Brunsli. Báo tệp lỗi, số lần thắng và dung lượng thực. Không yêu cầu thắng hai bộ này.
3. Tổng số byte lưu của ứng viên nhỏ hơn ít nhất 5% so với JPEG XL libjxl 0.11.2 effort 9 có dữ liệu tái lập JPEG. Mọi phí nằm trong gói. Với mọi phương pháp, nếu lớn hơn hoặc không hỗ trợ thì giữ nguyên tệp ngoài gói và tính đủ byte. Công bố cả kích thước trước lựa chọn. Nếu JPEG XL không khôi phục được tệp nào, kiểm tra thêm điều kiện 5% trên giao thành công.
4. Tỷ số thời gian CPU giải nén thấp hơn 5 lần JPEG XL. Chạy ba lượt giải nén trên gói thật, trung vị tổng giây CPU từng lượt, dùng cùng các tệp có hai gói hợp lệ. Tiến trình C++ riêng mỗi tệp, mỗi tiến trình một luồng, có I/O và khởi tạo. Dùng thời gian người dùng cộng hệ thống, loại bước kiểm tra ngoài. Đo thêm CPU nén một lượt. Ghi số liệu đối chứng Lepton và Brunsli riêng.
5. 1.000/1.000 tệp DXJ phải khôi phục đúng SHA-256 và cmp, không chấp nhận lỗi giải nén được đổi thành giữ nguyên. Phân biệt rõ chế độ chép nguyên, yêu cầu tối thiểu 99% thực sự mã hóa hệ số. Kiểm thử gói hỏng và UBSan trên mẫu riêng.

Chỉ công nhận đạt toàn bộ khi cả năm tiêu chí cùng đạt. Mọi phép thử sau khi mở kết quả thuộc đợt mới. Không tuyên bố kỷ lục hay khả năng bao phủ mọi loại JPEG.
