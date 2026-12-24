# DX-Audio V3.1b · Biên bản ngày 25/12/2026

**Chẩn đoán kỹ thuật đạt. Tập xác nhận ban đầu chưa đủ mẫu. Phép kiểm tra bổ sung đạt trên 6 tác giả mới.** Cấu trúc vị trí cuối vùng đem lại mức giảm nhỏ, 0,0170% dung lượng V3.1 trên tập bổ sung. Kết quả chính V3.1 vẫn là 2,9288% so với V2. Mốc 3% còn mở.

| Hạng mục | Kết quả |
|---|---|
| Tái lập luồng V2 và V3.1, kiểm kê đủ số bit | 28/28 trùng SHA-256 các bản lưu |
| Thử tắt đầu vào quá khứ trên cùng tệp | 4/4 giải nén đúng |
| Kiểm tra trên khóa P, R, E | 2.660, 87.846 và 4.624 trường hợp đạt |
| Thử cấu trúc E trên 14 bài phát triển | 14/14 nhỏ hơn V3.1, khôi phục đúng |
| Tập A chốt ban đầu | 3 tác giả, dưới ngưỡng 4. Chưa đủ điều kiện kết luận |
| Tập B chốt bổ sung trước khi đo | 6/6 nhỏ hơn V3.1 và đối chứng |
| Tất cả lượt giải nén mới | 45/45 đúng từng byte, gồm 4 can thiệp, 14 thử lại và 27 lượt trên tệp mới |

[Khóa giao thức](https://github.com/nclamvn/dx-audio/commit/5e5d48a4c0004c34f24a3def40c3dd15fddd8c76) · [Bộ đo và ba khóa](https://github.com/nclamvn/dx-audio/commit/f2286c87218f578dd409c8f719c9666401884925) · [Giao thức bổ sung](https://github.com/nclamvn/dx-audio/commit/e9252b2237a46b0f9c749fb34ab8570c4d4a5b3b) · [Chọn E](https://github.com/nclamvn/dx-audio/commit/79e25a930efd7fd8c2f0d535067c48b2a5c9c8f5) · [Khóa tập B](https://github.com/nclamvn/dx-audio/commit/438a498294a5e696b1c7dc4ef9b77dac4e700907)

## 1. Chênh lệch giữa các bản nhạc

Mức tiết kiệm tổng thể từ MP3 còn phụ thuộc vào cách MP3 ban đầu phân bổ bit. Phần tiết kiệm **tăng thêm** của V3.1 phụ thuộc nhiều vào khả năng dự báo các hệ số phổ có dấu. Trên 14 bài, trong 427.356 byte giảm thêm so với V2, khoảng 245.014 byte đến từ dấu (57,33%), 182.389 từ độ lớn, 84 từ phần mở rộng. Các phần còn lại tăng khoảng 131 byte. Phân bổ dùng vị trí thực tế phát bit, kể cả bit trì hoãn.

| Bài | kb/s | Giảm từ MP3 | Giảm thêm từ V2 | Điểm đoán dấu | Tăng khi bỏ lịch sử | Tăng theo V2 |
|---|---:|---:|---:|---:|---:|---:|
| Magic Space | 320 | 17,21% | 0,408% | 51,41% | 3.800 B | 0,208% |
| Dungeon theme | 320 | 29,77% | 3,722% | 67,47% | 37.781 B | 2,875% |
| The Insurgent | 128 | 18,75% | 0,574% | 51,86% | 3.770 B | 0,284% |
| Prepare your swords | 128 | 24,10% | 5,718% | 65,98% | 42.888 B | 3,769% |

Ở 320 kb/s, riêng độ lớn và dấu đóng góp lần lượt 9,73 và 1,76 điểm phần trăm của MP3 gốc ở Magic Space. Hai con số ở Dungeon theme là 17,13 và 5,78. Ở 128 kb/s, phần độ lớn và dấu tương ứng là 9,36 và 1,34 ở The Insurgent so với 11,97 và 3,41 ở Prepare your swords. Các thành phần khác có thể bù hoặc mở rộng khoảng cách. Xem [phân rã theo bài](tracks.csv).

**Mức can thiệp.** Mỗi bài được nén lại với tám đầu vào quá khứ trong vector mười chiều đặt về 0. Hai vị trí lân cận hiện tại và các ngữ cảnh cũ vẫn còn. Cả bốn tệp bị can thiệp đều tính thêm một byte chọn cấu hình. Khi so trên cùng tệp, chi phí tăng ít ở hai bài khó và tăng mạnh ở hai bài đối chứng. Kết quả xác định tác dụng của tám đầu vào với bộ mã này. Chưa xác định được nguồn gốc âm học như bản phối, nhạc cụ hay cách thu.

**Mức liên hệ.** Ở mỗi hệ số khác 0, RLS dài được 1 nếu đúng dấu, 0 nếu sai và ½ nếu dự báo bằng 0. Hệ số tương quan hạng Spearman của mức giảm thêm với điểm dấu là 0,921, với sai số dự báo chuẩn hóa là −0,965, với bitrate là −0,205. Khi bỏ lần lượt từng bài, tương quan với điểm dấu dao động từ 0,901 tới 0,945. Bỏ cả bốn bài trọng tâm còn 0,830. Trong bảy bài 128 kb/s, thứ hạng điểm dấu và mức giảm thêm trùng nhau. Đây là phân tích trên mẫu nhỏ, sau khi đã biết kết quả tổng hợp.

**Trong từng bài.** Trên 904 cửa sổ đạt yêu cầu, tính riêng từng bài cho 14 tương quan dương giữa điểm dấu và mức giảm bit phổ. Trung vị bằng 0,881. Khi dịch vòng chuỗi mức giảm đi nửa độ dài, trung vị còn −0,053. Phân tích dịch vòng là kiểm tra độ nhạy bổ sung. Cửa sổ gần nhau có phụ thuộc. Không dùng 904 làm số mẫu nhạc độc lập.

## 2. Ba cấu trúc đã kiểm tra

| Khóa | Đại lượng giữ nguyên | Lợi lý tưởng so với hiệu chỉnh thường | Bài có lợi |
|---|---|---:|---:|
| P | Quan hệ dấu khi đồng thời đảo cực tính | 905 B | 13/14 |
| R | Tỷ lệ độ lớn khi nhân chung một hệ số khác 0 trước khi chặn biên | 568 B | 10/14 |
| E | Khoảng cách và mẫu lân cận khi cùng dịch chỉ số và ranh giới cuối | 3.318 B | 14/14 |

Các số trên là chênh lệch chi phí log lý tưởng chia 8 và làm tròn. P và R chưa có xác nhận bằng tệp nén thật. Các phép thử chỉ kiểm tra đặc trưng trên miền đã nêu. Chưa có bằng chứng rằng phép chuyển tông, thay đổi âm lượng hoặc đảo cực tính bản thu giữ nguyên độ dài mã.

**Vì sao E có tác dụng?** MP3 có vùng count1 gồm các nhóm bốn hệ số với độ lớn 0 hoặc 1. Trong 122.331 cặp cùng vùng có ít nhất hai nhóm, nhóm ngay trước nhóm cuối toàn 0 ở 61.856 trường hợp (50,56%). Nhóm cuối toàn 0 ở 3.180 trường hợp (2,60%). Theo thứ tự bộ nén đọc, nếu ba giá trị đầu là 0, xác suất giá trị thứ tư khác 0 ở nhóm trước là 8.721/70.577 (12,36%) và ở nhóm cuối là 4.602/7.782 (59,14%). Vì thế nên điều chỉnh xác suất, không được tự suy ra giá trị còn lại.

Với chỉ số p và giới hạn L, khóa dùng d = L − 1 − p. Thay cả p và L bằng p + k và L + k giữ nguyên d. Các hệ số lân cận đã giải mã cung cấp mẫu khác 0 tương ứng. Bộ giải mã biết L, nên không cần gửi danh sách vị trí. Đây là quan sát trên cách tổ chức luồng MP3, không khẳng định tính mới trong toàn bộ tài liệu nén.

## 3. Lợi ích ròng và quyết định

| Tập | V3.1 | Chỉ hiệu chỉnh | Dùng E | Tiết kiệm từ V3.1 |
|---|---:|---:|---:|---:|
| A, 3 bài | 2.573.302 | 2.573.307 | 2.572.713 | 589 B |
| B, 6 bài | 6.012.334 | 6.012.335 | 6.011.312 | 1.022 B |

Bộ mã E nhỏ hơn đối chứng trên cả sáu tệp B và tiết kiệm 1.023 byte so với tổng đối chứng. Cả hai phương án mới đều tính thêm một byte so với đầu tệp V3.1. Các tệp B chưa được dùng để chọn khóa. Tập A không đạt kích thước tối thiểu đã chốt. Không gộp A và B để thay đổi quyết định này.

Đo lại trên 14 bài phát triển, E tiết kiệm thực 3.407 byte so với V3.1, còn 14.160.551 byte (giảm 2,9522% so với V2). Còn thiếu 6.977 byte để chạm 3%. Đây là phép đo bổ sung trên tập đã dùng chọn E.

**Ưu tiên V3.2.** Giữ E làm đối chứng. Thử riêng dự báo sai số có dấu theo nhiều độ dài lịch sử, đặc biệt ở đoạn có điểm dự báo gần 50%. Cố định cấu hình trước khi mở một tập nhạc mới có cả giọng hát, mono và nhiều bộ mã MP3. Đo chi phí thời gian lẫn số byte. Cần kiểm định độc lập trước khi tuyên bố vượt ngưỡng.

[Phương pháp, giới hạn và cách chạy](README.md) · [Phép đo từng cửa sổ](windows.csv) · [Các bài mới](validation.csv) · [Dữ liệu kiểm toán](evidence.json)
