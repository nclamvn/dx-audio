# Khóa ứng viên trước khi chạy trên bộ mới

Giữ phiên bản thư mục gate41b tại commit chứa tệp này. Tất cả JPEG trong thử nghiệm phát triển thuộc 39 mẫu V4.1. Đối chứng 1.000 tệp đã chạy riêng trong khi phát triển. Chỉ kiểm tra tiến độ và sự cố công cụ trước khóa. Không đưa tham số suy ra từ tập mới vào bộ nén. Sau khóa chỉ cho phép sửa lỗi kỹ thuật có công bố, không chọn lại mô hình.

## Lựa chọn

| Mẫu phát triển | Tổng byte trên 39 ảnh | Chênh lệch so với JPEG XL |
|---|---:|---:|
| V4.1 gốc | 2.791.024 | −7,15% |
| 8 đặc trưng và bộ mã số học cũ | 2.801.260 | −6,81% |
| Chuẩn hóa khoảng mã theo byte | 2.801.208 | −6,81% |
| Rút gọn dự báo dấu và phần thấp | 2.811.302 | −6,47% |
| **Chỉ chiếu biên sau khi biết hệ số khác 0** | **2.810.588** | **−6,50%** |
| Ghép ngữ cảnh theo phép đổi dấu | 2.811.135 | −6,48% |

Chọn dòng in đậm vì đạt cân bằng tốc độ và dung lượng trên tập phát triển. Mỗi phép thử phát triển là ước lượng sàng lọc. Số đo chính thức dùng ba lượt giải nén xen kẽ theo tệp. Các định dạng DXJ1 và DXJB khác nhau. Không đọc chéo. Gói DXJB tự chứa, từ chối sai mã, sai độ dài, lỗi CRC hoặc SHA-256 sau phục hồi.

CPU đo bằng getrusage trên tiến trình con riêng với hai bộ giải nén, thứ tự xen kẽ theo lượt và chỉ số tệp. Từng gói phải khớp mã băm đã ghi và từng tệp giải nén đều kiểm tra SHA-256, cmp. Một tệp bất kỳ hỏng ở đường DXJ làm trượt thử nghiệm.
