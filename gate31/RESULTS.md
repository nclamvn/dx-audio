# Nghiệm thu DX-Audio V3.1 · 25/12/2026

**Chưa đạt Gate V3.1.** Cấu hình kết hợp tiết kiệm 427.356 byte, tương đương 2,9288% dung lượng V2. Để đạt 3% cần tệp nén có tổng dung lượng tối đa 14.153.574 byte. Kết quả thực tế 14.163.958 byte, lớn hơn ngân sách 10.384 byte.

Đã [chốt bộ mã, tiêu chí và 14 tệp](https://github.com/nclamvn/dx-audio/commit/78140b9d23b1875e30a995c392f13ad92c8381a6) sau thử nghiệm phát triển. Đã [công bố dự báo](https://github.com/nclamvn/dx-audio/commit/e07ce5300eea5ac97f776926dfabd87a1cf1be7c) sau khi đo ba cấu hình riêng và trước lần nén kết hợp đầu tiên trên tập này. Không điều chỉnh mô hình theo kết quả. Cùng nhóm triển khai và đo, dữ liệu tách riêng theo tệp và tên tác giả. Không có xác nhận của bên thứ ba.

## So sánh cùng 14 tệp MP3

Tổng đầu vào 18.420.006 byte. Tính cả đầu tệp, byte lưu cấu hình của V3.1 và mọi dữ liệu phụ. Dấu âm ở cột tiết kiệm biểu thị tệp lớn hơn V2.

| Phương án | Tổng byte | Giảm từ MP3 | Tiết kiệm so với V2 | Số tệp nhỏ hơn V2 |
|---|---:|---:|---:|---:|
| packMP3 1.0g | 15.379.588 | 16,506% | -5,402% | 0 |
| V2 cố định | 14.591.314 | 20,786% | mốc | mốc |
| V2 + liên kênh | 14.557.469 | 20,969% | 0,232% | 13 |
| V2 + thời gian | 14.182.969 | 23,002% | 2,799% | 14 |
| V2 + phân bố | 14.579.444 | 20,850% | 0,081% | 14 |
| V3.1 kết hợp | 14.163.958 | 23,106% | 2,929% | 14 |

V3.1 nhỏ hơn packMP3 1.215.630 byte (7,904%). Mức tăng so với V2 là 2,320 điểm phần trăm nếu dùng MP3 gốc làm mẫu số. Có 0/14 tệp giảm ít nhất 35% từ MP3 gốc và 0/14 tệp giảm ít nhất 40%.

## Phần đóng góp và độ ổn định

Mô hình thời gian đóng góp nhiều nhất khi đo riêng, tiết kiệm 408.345 byte. Ghép thêm hai nhóm khác chỉ tăng mức tiết kiệm thêm 19.011 byte. Tổng lợi ích đo riêng lớn hơn lợi ích kết hợp 26.704 byte. Chưa tách riêng từng tương tác cặp. C làm tăng 1 byte trên Creepy/Horror BG Music. Cấu hình kết hợp thua T riêng ở 1 tệp.

Kiểm tra bổ sung sau thử nghiệm cho thấy nếu biết trước lựa chọn tốt nhất giữa V2, C, T, D và CTD cho từng bài, tổng tối thiểu trong năm lựa chọn là 14.163.770 byte. Ngay cả khi miễn phí chọn cấu hình, kết quả đó còn thiếu 10.196 byte so với mốc 3%. Con số này chỉ xét năm luồng đã đo.

Mức giảm thêm trung vị là 2,635%. Có 5/14 tệp đạt mốc 3%. Nếu lần lượt bỏ toàn bộ bài của từng tác giả, mức giảm thêm theo tổng dao động từ 2,693% đến 3,289%. Đây là phân tích độ nhạy. Không bỏ tệp nào trong quyết định chính.

## Kiểm tra dự báo và khôi phục

Tổng dự báo 14.163.793 byte, lệch 165 byte. Sai số tuyệt đối trung bình 11,79 byte, lớn nhất 21 byte. Sai số lớn nhất theo MP3 gốc 0,000964 điểm phần trăm, ngưỡng 0,02. Có 0 tệp vượt cận trên. Dự báo phân loại đúng 14/14 tệp khi so với ngân sách 97% dung lượng V2 đã đo.

Tất cả 84 lần kiểm tra trên sáu phương án trùng độ dài, SHA-256 và từng byte. Giải nén bằng tiến trình mới. Mỗi lần chạy còn đối chiếu bằng cmp. Việc này xác nhận khôi phục nguyên tệp MP3 được cung cấp.

| Bài | V2 | Dự báo CTD | Cận trên | CTD thật | Giảm thêm |
|---|---:|---:|---:|---:|---:|
| Creepy/Horror BG Music | 330.580 | 287.215 | 287.272 | 287.219 | 13,117% |
| "Prepare your swords" | 1.137.914 | 1.072.834 | 1.073.028 | 1.072.846 | 5,718% |
| Sad Scene Music (What is Left) | 1.679.414 | 1.600.465 | 1.600.745 | 1.600.483 | 4,700% |
| Dungeon theme | 1.314.271 | 1.265.339 | 1.265.605 | 1.265.356 | 3,722% |
| Magic Town | 935.220 | 901.010 | 901.194 | 901.022 | 3,657% |
| Dark Shrine Loop | 750.356 | 730.204 | 730.324 | 730.211 | 2,685% |
| Small Things | 1.279.421 | 1.245.484 | 1.245.691 | 1.245.498 | 2,651% |
| Retro Space BGM | 259.785 | 252.982 | 253.024 | 252.984 | 2,618% |
| Instrumental music(3) | 752.756 | 733.172 | 733.289 | 733.180 | 2,601% |
| Item Shop | 1.119.224 | 1.090.442 | 1.090.653 | 1.090.456 | 2,570% |
| 1 minute. | 820.779 | 805.086 | 805.216 | 805.094 | 1,911% |
| tEcHNo gEeK | 1.060.059 | 1.043.121 | 1.043.317 | 1.043.134 | 1,597% |
| The Insurgent | 1.325.561 | 1.317.941 | 1.318.162 | 1.317.956 | 0,574% |
| Magic Space | 1.825.974 | 1.818.498 | 1.818.823 | 1.818.519 | 0,408% |

## Chi phí và hạn chế

Tỷ số thời gian theo trung vị của từng tệp là 2,70 lần khi nén và 2,80 lần khi giải nén so với V2. Dự báo chi tiết tốn 75,3% thời gian nén. Các lượt đo chạy trên máy dùng chung với mức tải khác nhau. Không suy rộng các tỷ số này thành hiệu năng phần cứng.

Mẫu gồm nhạc CC0 từ OpenGameArt, 14 bản stereo, 13 tên tác giả, cùng tần số lấy mẫu 44,1 kHz. Phép thử chưa đại diện cho các thư viện nhạc thương mại, bản thu có lời, MP3 mono hoặc tần số lấy mẫu khác. Hiện chưa bảo đảm khả năng giải mã chéo kiến trúc. [Quy trình tái lập](README.md) · [Dữ liệu từng tệp](results.csv) · [Tổng hợp](summary.json).

## Nhật ký kiểm tra

Biên dịch lại từ kho sạch và kiểm tra Retro Space BGM cho ra cùng 252.984 byte, trùng cả SHA-256 của bản nén và khôi phục đúng 357.754 byte MP3. Sau khi đo, đã thêm lệnh nhập thư viện sys bị thiếu ở phần trả mã thoát của report.py. Không thay đổi thuật toán, dự báo, dữ liệu, phép tính chỉ số hay tiêu chí. Mã thoát 1 báo không đạt ngưỡng đã định.
