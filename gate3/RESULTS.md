# Gate V3.0 · Nghiệm thu dự báo dung lượng

**Đạt tiêu chí dự báo và toàn vẹn dữ liệu trên 11 MP3 mới.** DXV2 nén 24.296.302 byte còn 18.436.069 byte, giảm 24,12% theo tổng dung lượng. Trung bình không trọng số theo tệp là 25,58%. Hai tệp vượt cả 35% và 40%. V3.0 đo khả năng của DXV2. Mục tiêu giảm 35–40% trên cả tập vẫn còn mở.

Đã công bố [tiêu chí](https://github.com/nclamvn/dx-audio/commit/ecd50bd8ccf2312f34c40a7033016b1f0b78f93d) và [22 dự báo](https://github.com/nclamvn/dx-audio/commit/5e0bab2c319089200309e92f5d1ad18ef1a5bc47) trước khi nén tập mới. Tập hiệu chỉnh gồm 10 bản cũ. Tập thử gồm 11 bản CC0 từ 9 tên tác giả khác với tập hiệu chỉnh. Các tệp chủ yếu là nhạc trò chơi, chưa đủ đại diện cho nhạc có lời hoặc các bộ mã hóa khác. Đây là kiểm tra trên dữ liệu tách riêng do cùng nhóm thực hiện.

| Phép đo | Ngưỡng đã chốt | Kết quả |
|---|---:|---:|
| Sai số tuyệt đối trung bình, nhanh | ≤ 2,5 điểm % | 0,5410 điểm % |
| Sai số lớn nhất, nhanh | ≤ 7 điểm % | 1,6160 điểm % |
| So với dự báo cố định giảm 25,136% | < 10,8756 điểm % | 0,5410 điểm % |
| Tốc độ nhanh so với nén, trung vị | ≥ 3 lần | 7,42 lần |
| Sai số lớn nhất, chi tiết | ≤ 0,02 điểm % | 0,000951 điểm % |
| Vượt cận trên dự toán của DXV2 | 0 | 0 |
| Giải nén trùng từng byte, đúng tổng bit và trùng luồng DXV2 | 11/11 | 11/11 |

Bộ đo chi tiết dự báo thấp hơn thực tế ở cả 11 tệp, sai từ 5 đến 36 byte và trung bình 18,82 byte. Tốc độ trung vị 0,996 lần tốc độ nén. Cận trên dự toán lớn hơn dung lượng thật từ 76 đến 526 byte. Dùng cận trên nếu cần dự trù chỗ lưu, với các điều kiện trong [tài liệu](README.md). Chưa có cận dưới cho mọi phương pháp nén.

Khoảng tham khảo nhanh bao phủ 11/11 quan sát. Khi xét mức giảm 35%, cả 10 kết luận rõ ràng đều đúng. Với Gem Popper Piano Tune, ngưỡng 479.503 byte nằm trong khoảng 466.073 đến 519.611 byte. Công cụ tự chuyển sang chấm chi tiết, dự báo 485.371 byte. Thực tế 485.378 byte, vượt ngân sách 5.875 byte. Ở ngưỡng 40%, cả 11 kết luận nhanh đều đúng. Chưa có bảo đảm xác suất trên tệp tiếp theo.

## Dự đoán và kết quả tính theo byte

| MP3 | Gốc | Nhanh | Chi tiết | Cận trên DXV2 | Nén thật | Giảm |
|---|---:|---:|---:|---:|---:|---:|
| Haunting piano | 2.336.600 | 992.122 | 993.880 | 994.074 | 993.894 | 57,46% |
| Skulls adventure music | 1.966.498 | 1.093.301 | 1.061.504 | 1.061.779 | 1.061.522 | 46,02% |
| Gem Popper Piano Tune | 737.698 | 492.842 | 485.371 | 485.477 | 485.378 | 34,20% |
| Melody Vollen | 2.489.781 | 1.904.705 | 1.891.396 | 1.891.734 | 1.891.417 | 24,03% |
| Adventure Time | 1.381.272 | 1.084.584 | 1.080.543 | 1.080.729 | 1.080.555 | 21,77% |
| Jazzy blues | 2.103.507 | 1.659.530 | 1.658.455 | 1.658.767 | 1.658.475 | 21,16% |
| This Is The Funny Song (C64 Chiptune) | 3.366.785 | 2.765.067 | 2.757.786 | 2.758.247 | 2.757.815 | 18,09% |
| Happy Adventure (Loop) | 636.925 | 537.749 | 530.897 | 530.978 | 530.902 | 16,65% |
| Kuesopop - Takeover (Electronic Music) | 4.205.262 | 3.608.094 | 3.591.080 | 3.591.642 | 3.591.116 | 14,60% |
| Metal Song - Energetic | 1.578.937 | 1.361.354 | 1.355.086 | 1.355.305 | 1.355.100 | 14,18% |
| Andy's report (8bit and piano ver) | 3.493.037 | 3.020.044 | 3.029.864 | 3.030.352 | 3.029.895 | 13,26% |

## Dung lượng còn nằm ở đâu?

Tính theo phần trăm số bit đã ghi ra. Bit trì hoãn tính vào sự kiện thực sự ghi bit. Độ lớn gồm cả các hệ số nhỏ. Phần khác gồm đầu tệp, thẻ, thông tin điều khiển, hệ số tỷ lệ và dữ liệu phụ.

| Tập | Tệp nén (byte) | Độ lớn | Dấu | Mở rộng | Khác |
|---|---:|---:|---:|---:|---:|
| 10 bản hiệu chỉnh | 18.552.563 | 67,42% | 22,44% | 5,72% | 4,43% |
| 11 bản mới | 18.436.069 | 64,71% | 20,30% | 7,49% | 7,50% |

Tỷ lệ làm tròn độc lập. Trên tập cũ, để đạt mức giảm 35% phải tiết kiệm thêm 2.083.239 byte. Ngay cả bỏ toàn bộ phần khác cũng không đủ. Trên tập mới cần tiết kiệm thêm 2.643.473 byte. Thử hiệu chỉnh xác suất dựa trên sai số trước đó chỉ cải thiện chi phí lý tưởng tương đương 5.592 byte trên tập mới và 5.873 byte trên tập cũ. Một số nhóm ký hiệu còn tệ hơn, ví dụ bit mở rộng của Jazzy blues tăng khoảng 14 bit. Chưa có tệp nén theo bộ xác suất mới. Phép thử này chỉ thăm dò một nguồn dư thừa.

Hai ví dụ công khai trong tập cũ là Go Lucky giảm 36,45% và Cyberpunk Moonlight Sonata giảm 16,11%. Chi phí độ lớn và dấu lần lượt chiếm 54,39% và 78,15% dung lượng **MP3 gốc**. Hệ số tương quan hai kênh sau giải mã PCM lần lượt xấp xỉ 1,00 và 0,51. Khác biệt này gợi ý thử mô hình liên kênh trong V3.1. Còn nhiều yếu tố gây nhiễu như bản phối và cách tạo MP3.

Trong [bảng phân bổ cũ](reference_ledger.json), orig và size là byte, header và bits tính bằng bit. corr là tương quan Pearson giữa hai kênh PCM float32 do FFmpeg giải mã, side_mid là tỷ số năng lượng tín hiệu hiệu trên tín hiệu tổng. [Dữ liệu mới](actuals.json) ghi riêng tổng bit, chi phí ước tính có dấu và mã kiểm tra. Xem [CSV](results.csv) hoặc chạy `python3 gate3/report.py` để tính lại tiêu chí từ hồ sơ.
