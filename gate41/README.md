# DX-Core V4.1 · Tái nén JPEG giữ nguyên từng byte

**Đạt ba tiêu chí đã khóa trên 39 tệp.** DXJ giảm 20,78% so với JPEG đầu vào và tạo gói nhỏ hơn JPEG XL 7,15% ở cấu hình thử. Bộ đọc DXJ cần thời gian CPU gấp 29,33 lần bộ đọc JPEG XL trong phép đo dưới đây. Đây là nguyên mẫu nghiên cứu, cần giữ lại tệp gốc.

[Tiêu chí đã khóa](https://github.com/nclamvn/dx-audio/commit/91de3fa91d3b4b7c360ff379ffde16f3812c117e) · [Mã đã khóa trước phép thử](https://github.com/nclamvn/dx-audio/commit/ce9410b14e077fa608427b25360db707e3e2d8bc) · [Hướng dẫn chạy](REPRODUCE.md) · [Số liệu tổng hợp](summary.json)

## 1. Kết quả thực đo

| Số byte lưu | 24 ảnh Kodak | 15 JPEG Exif | Tổng cộng |
|---|---:|---:|---:|
| JPEG đầu vào | 2.190.039 | 1.332.937 | 3.522.976 |
| Zstandard 19, giữ gốc nếu nhỏ hơn | 2.185.273 | 1.306.366 | 3.491.639 |
| JPEG XL, libjxl 0.11.2, effort 9 | 1.874.675 | 1.131.225 | 3.005.900 |
| DXJ tắt dự báo từ khối kề | 1.839.988 | 1.113.804 | 2.953.792 |
| **DXJ V4.1** | **1.740.942** | **1.050.082** | **2.791.024** |
| Giảm so với JPEG | 20,51% | 21,22% | 20,78% |
| Nhỏ hơn JPEG XL | 7,13% | 7,17% | 7,15% |
| Giảm thêm nhờ khối kề | 5,38% | 5,72% | 5,51% |

Tỷ lệ tính từ tổng byte. So với JPEG XL, chênh lệch là 214.876 byte. DXJ nhỏ hơn ở 39/39 tệp, biên độ từ 1,09% đến 12,62%. Tổng gói Zstandard chưa áp dụng giữ nguyên là 3.491.824 byte. DXJ, bản tắt dự báo và JPEG XL đều tính toàn bộ gói vì không cần giữ nguyên tệp nào.

- **Kỹ thuật đạt.** Cả 39 tệp đều đi qua mã hóa hệ số. Mỗi tiến trình giải nén DXJ chỉ nhận gói và đường dẫn đích. Bốn phương pháp đều khôi phục đúng SHA-256 và vượt qua cmp. Bản dựng sạch tái lập cả 78 gói DXJ ở hai chế độ với cùng mã băm. Bản tối ưu và bản UBSan đều vượt 18 lượt thử biên cùng 72 ca từ chối gói hỏng.
- **Giá trị phương pháp đạt.** Cả hai nhóm giảm hơn 10%, thắng Zstandard và vượt mốc giảm thêm 1% khi bật thông tin khối kề. Tắt đặc trưng và dự báo từ trái, trên nhưng giữ sai phân DC theo thứ tự JPEG, thứ tự mã, mô hình học và cách lưu phần phụ. Phép so sánh này xác nhận đóng góp chung của các đặc trưng không gian. Chưa tách riêng từng đặc trưng.
- **Cạnh tranh về dung lượng đạt.** Cả hai nhóm đều nhỏ hơn JPEG XL ở cấu hình đã khóa. Dùng chế độ tái dựng JPEG của [libjxl](https://github.com/libjxl/libjxl/tree/v0.11.2), xác nhận hai chương trình sử dụng API C cho cùng mã băm gói trên mọi tệp. Kết quả không xác lập kỷ lục trên mọi bộ mã hay mọi loại ảnh.

## 2. Cơ chế và nguồn tiết kiệm

[Đầu đọc JPEG](jpeg.hpp) lấy bảng lượng tử, bảng Huffman, thứ tự thành phần và hệ số DCT nguyên. Trước khi nén, chương trình dựng lại JPEG từ các hệ số rồi so từng byte để phát hiện cách ghi không chuẩn. Không đi qua ảnh điểm màu và không lượng tử hóa lại.

[Đầu nối](model.hpp) mã hóa số hệ số AC khác 0 của mỗi khối, vị trí, độ lớn và dấu. Dùng các khối đã đọc để dự đoán hệ số và chiếu đường biên chung. DC được xử lý sau AC để hai phía cùng biết cấu trúc bên trong khối. Khoảng cách đến giá trị DC tham chiếu được xếp hạng khả nghịch trên 4.095 giá trị. [DX-Core](../core/) cập nhật dự báo sau mỗi bit. Phép trộn cố định gồm 88% dự báo logistic và 12% dự báo phân cấp, với điều chỉnh riêng ở bit dấu. Đây là một phép thử khai thác quan hệ thống kê, không chứng minh tính bất biến chính xác hay tính mới toán học.

[Gói DXJ1](dxj.cpp) có 60 byte cố định gồm các trường điều khiển, SHA-256 tệp nguồn và CRC32 của gói. Phần phụ lưu tiêu đề JPEG gốc, bit đệm và phần đuôi bằng Zstandard. Phần hệ số dùng bộ mã số học của V4.0. Luồng JPEG gốc được dựng lại với đúng bảng Huffman, byte chèn, dấu khởi động lại và phần phụ.

Trong 731.952 byte giảm được, chênh lệch giữa vùng scan và tải mã hệ số là 704.732 byte. Phần chênh còn lại sau khi tính cả tiêu đề gói là 27.220 byte. Phép đối chứng riêng với cùng phần phụ đo được 162.768 byte nhờ dự báo không gian. Khoản này nằm trong lợi ích tổng, không cộng lần thứ hai.

## 3. Thời gian CPU

| Trung vị tổng thời gian CPU trên 39 tệp | DXJ | JPEG XL | DXJ / JPEG XL |
|---|---:|---:|---:|
| Nén | 23,588 giây | 16,096 giây | 1,47 lần |
| Giải nén | 21,701 giây | 0,740 giây | 29,33 lần |

Ba lượt đo trên cùng môi trường Linux x86-64. Mỗi tệp chạy tiến trình C++ mới, một luồng mỗi tiến trình, hai tệp có thể chạy đồng thời. Cộng thời gian CPU người dùng và hệ thống của các tiến trình con, gồm khởi tạo, đọc ghi và kiểm tra có sẵn của từng chương trình. SHA-256 và cmp đối chiếu bên ngoài không tính vào thời gian. Đây là số đo chương trình trọn vẹn trong môi trường thử. Cần phân tích chi phí khởi tạo và cập nhật theo bit trước khi dùng cho truy xuất thường xuyên.

[Lượt 1](native1.csv) · [Lượt 2](native2.csv) · [Lượt 3](native3.csv) · [Chương trình so thời gian](native.py)

## 4. Dữ liệu và giới hạn

- [24 PNG Kodak](https://github.com/MohamedBakrAli/Kodak-Lossless-True-Color-Image-Suite/tree/dd2e1105fe8d9afe1120cd7e4c0e5e41f509a81b/PhotoCD_PCD0992) được tạo thành JPEG chất lượng 85, lấy mẫu 4:2:0. Đích khôi phục là JPEG này. 15 [JPEG Exif](https://github.com/ianare/exif-samples/tree/5332a9cf0220e9c6c93f88a187daa90808051e10/jpg/exif-org) được dùng nguyên trạng. Nguồn và SHA-256 có trong [danh sách khóa](panel.json). Không đưa ảnh lên kho.
- [Khảo sát ngoài đề cương](sensitivity.csv) trên 6 cảnh Kodak trùng nội dung với nhóm đầu, lấy số 04, 08, 12, 16, 20 và 24. Dùng chất lượng 95, màu 4:4:4 và bảng Huffman tối ưu. 1.140.197 byte JPEG thành 915.520 byte DXJ so với 973.563 byte JPEG XL. Cả sáu tệp phục hồi nguyên vẹn. Không tính các cảnh lặp thành mẫu độc lập.
- DXJ thử nghiệm hỗ trợ SOF0 tuần tự 8 bit, một scan, một hoặc ba thành phần trong giới hạn của đầu đọc. JPEG progressive, dữ liệu không được hỗ trợ hoặc khó tái lập chính xác đi qua chế độ chép nguyên bản có phí. Không quảng bá chế độ đó là nén. Giới hạn thử 32 MiB đầu vào và 500.000 khối. Chưa kiểm tra độ ổn định liên nền tảng, chưa đặc tả định dạng lưu trữ bền vững và chưa nghiệm thu với dữ liệu không tin cậy.

[Bảng DXJ từng tệp](dx.csv) · [Bảng đối chứng](baselines.csv) · [Mã kiểm toán](audit.py) · [Mã băm bằng chứng](evidence.sha256)
