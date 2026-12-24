# Nghiệm thu DX-Audio V3.3 · 25/12/2026

**Chưa đạt mục tiêu 3%.** Cấu hình 44 tạo 9.708.078 byte, giảm 177.839 byte so với V2 và 5.259 byte so với V3.2. Trần để đạt 3% là 9.589.339 byte. Khoảng cách còn lại là 118.739 byte. Giữ nguyên tiêu chí và phiên bản ổn định.

## Tập tính điểm và mốc khóa

1. [Khóa tập và tiêu chí](https://github.com/nclamvn/dx-audio/commit/d2275b67a7becf363807cec9e278e5ff8f682b3e) trước khi đo DX trên tập này.
2. [Chốt cấu hình 44 và đối chứng 60](https://github.com/nclamvn/dx-audio/commit/04615a1f88bd758930df7bf7c73c9acc46ab2215) sau khảo sát trên tập phát triển cũ. Giữ nguyên V3.2 cấu hình 6.
3. [Ghi dự báo 28 tệp](https://github.com/nclamvn/dx-audio/commit/712ba95efb7cec4bcf1f47570e5b823a25bfdc2e) trước khi ghi kho nén.
4. [Ghi kết quả V2 và V3.3](https://github.com/nclamvn/dx-audio/commit/2b9328c82aaac8a8c63332498f703561bafd6680) rồi tách phép thử tắt joint stereo khỏi nghiệm thu.

Bốn bản nguyên tệp đã qua xét tiêu chí thu thập trước đây nhưng chưa đo DX. Sáu bản mới khác gồm hai bài hát ngắn, hai bản hợp xướng và hai bản thính phòng. Chọn một MP3 định trước trên mỗi bản thu. Các biến thể bổ sung chỉ dùng cho đối chứng. Đã kiểm tra SHA-256 của cả 28 MP3 với 54 MP3 công khai trước đây. Không phát hiện bản trùng chính xác. Thử nghiệm có chung nhóm biểu diễn hoặc người đóng góp ở một số nguồn nên chưa đại diện cho thị trường nhạc. Tất cả thông tin nguồn và mốc trích đoạn nằm trong [panel.json](panel.json).

## Tổng dung lượng có tính phần đầu tệp

| Tập | V2 (byte) | V3.3 (byte) | Giảm từ V2 | Bớt từ V3.2 (byte) |
|---|---:|---:|---:|---:|
| 4 MP3 nguyên tệp | 7.576.221 | 7.430.809 | 1,9193% | 4.721 |
| 6 trích đoạn đã chọn | 2.309.696 | 2.277.269 | 1,4040% | 538 |
| **10 tệp chính** | **9.885.917** | **9.708.078** | **1,7989%** | **5.259** |
| 28 tệp, chỉ mô tả | 16.573.863 | 16.291.834 | 1,7016% | 7.312 |

Tổng đầu vào 12.079.214 byte. Tỷ lệ giảm từ MP3 là 19,6299%. Điểm chính bằng 100 lần tổng byte tiết kiệm chia tổng byte V2. Trung vị từng bài là 1,3878%. Cả 10 tệp đều nhỏ hơn V2. Chỉ Dream Ambience đạt trên 3% với 3,4772%. Khi lần lượt bỏ từng bản thu, tỷ lệ gộp nằm trong khoảng 1,3681% đến 1,9863%. Phép kiểm tra độ nhạy này chưa cho phép suy ra khoảng tin cậy.

Trên cùng 10 đầu vào, V3.2 tạo 9.713.337 byte. V3.3 tốt hơn 9/10 tệp, riêng Magnificat-S1 tăng 2 byte. Trên 28 tệp, 27 nhỏ hơn V3.2. Cần dùng so sánh theo cặp này vì điểm V3.2 của đợt trước được đo trên bản nhạc khác.

## Bộ chọn đã làm được gì?

Với mỗi quyết định nhị phân, lấy xác suất p từ V3.2. Tính một hiệu chỉnh logistic học trực tuyến từ 16 đặc trưng đã có ở phía giải mã, gồm dấu tương đối, độ lệch so với ngưỡng, sai số dự báo trước đó, thông tin kênh và mức dao động. Trộn ba phần xác suất đã hiệu chỉnh với một phần p để có q. Với bit mở rộng giữ nguyên p.

Ở mỗi ngữ cảnh, cập nhật điểm sau khi đã biết bit thật bằng chênh lệch chi phí mã hóa lý tưởng, tương đương log₂(q(y)/p(y)). Dùng đơn vị 1/4.096 bit, giới hạn ±32 bit và trừ phần nguyên hướng về 0 của điểm chia 8.192 mỗi bước. Khi điểm không dương thì dùng p, từ 2 bit trở lên thì dùng q. Ở giữa dùng nội suy với trọng số lượng tử hóa theo 1/256. Hai phía tính cùng quyết định từ lịch sử. Luồng không chứa cờ chọn cho từng bit.

| Đối chứng | Byte thực | Chênh so với V3.2 |
|---|---:|---:|
| V3.2 | 9.713.337 | 0 |
| Luôn bật hiệu chỉnh, cấu hình 60 | 9.714.274 | +937 |
| Bộ chọn, cấu hình 44 | 9.708.078 | −5.259 |

Bộ chọn tiết kiệm 6.196 byte so với luôn bật và thắng cả 10 cặp chính. Tác dụng ròng so với V3.2 chỉ là 0,0541%. Trên 5 tệp phát triển cũ, hai cấu hình 44 và 60 lần lượt tạo 2.799.256 và 2.799.667 byte.

| Bit lý tưởng tiết kiệm của V3.3 | Từ V2 | Từ V3.2 | Từ luôn bật |
|---|---:|---:|---:|
| Bằng 0 hay khác 0 | 234.310 | 8.465 | 4.726 |
| Ngưỡng độ lớn | 472.525 | 8.532 | 40.163 |
| Dấu | 716.032 | 25.075 | 4.710 |
| Phần mở rộng | 0 | 0 | 0 |

Số bit làm tròn gần nhất. Dấu đóng góp 59,6% lợi ích lý tưởng tăng thêm so với V3.2. Ép bật hiệu chỉnh khiến phần ngưỡng độ lớn tốn thêm 31.631 bit so với V3.2. Cho phép quay về dự báo gốc khắc phục phần này. Số bit của bốn nhóm không bao gồm mọi chi phí của kho nén. Chênh lệch byte thực quy ra bit trừ chênh lệch lý tưởng trên bốn nhóm lần lượt là −154,99 bit, −0,03 bit và −31,31 bit cho ba cột. Tái mã hóa V2 khi gắn bộ đếm cho kết quả trùng SHA-256 với V2 ban đầu trên cả 28 tệp.

## Thời gian và dự báo

| Chiều | V2 (giây) | V3.3 (giây) | Trung vị tỷ số | P90 | Lớn nhất |
|---|---:|---:|---:|---:|---:|
| CPU nén | 85,591 | 241,351 | 2,796× | 3,047× | 3,214× |
| CPU giải nén | 88,493 | 228,942 | 2,644× | 3,091× | 3,217× |
| Thời gian thực nén | 85,935 | 242,366 | 2,801× | 3,046× | 3,207× |
| Thời gian thực giải nén | 88,871 | 229,699 | 2,642× | 3,093× | 3,228× |

Các cột giây là tổng thời gian từng tệp, có tác vụ trùng giờ. Tỷ số tính theo cặp rồi lấy trung vị hoặc phân vị theo thứ hạng. Đạt ngưỡng CPU trung vị 3× ở cả hai chiều. Hai tệp vượt 3× mỗi chiều. Một lượt ghép cặp luân phiên thứ tự trên Linux x86-64, AMD EPYC 9V74, 9 CPU khả dụng, tối đa 8 tiến trình xử lý tệp, GCC 14.2, Python 3.12.16. Giữ bản dựng V2 ban đầu. V3.2 và V3.3 dùng -O3 -march=x86-64-v4 -mprefer-vector-width=512 -mtune=znver4 -ffp-contract=off. Đây là chi phí các bản thực thi trên máy đo. Chưa tách tác động tối ưu trình biên dịch hay đo biến thiên qua nhiều lần chạy.

Dự báo trước khi nén cho 10 tệp chính là 9.707.966 byte, thấp hơn thực tế 112 byte. Có 28/28 tệp trong trần dự báo. Sai lệch tuyệt đối lớn nhất 24 byte. Sai lệch theo dung lượng MP3 lớn nhất 0,001248 điểm phần trăm, đạt ngưỡng 0,02. Lượt dự báo tốn 248,878 giây CPU trên tập chính, cao hơn 241,351 giây để nén trực tiếp.

## Cấu trúc hai kênh

| Cùng 6 đoạn nhạc, 128 kb/s tổng | Giảm từ V2 | Byte bớt từ V3.2 |
|---|---:|---:|
| LAME mono | 0,8224% | 176 |
| LAME stereo | 1,6937% | 1.170 |
| Shine mono | 0,9401% | 135 |
| Shine stereo | 2,9099% | 1.110 |

Trong cả 6 cặp của từng bộ mã, stereo cho tỷ lệ giảm từ V2 lớn hơn mono. Cùng số kênh, Shine cho tỷ lệ lớn hơn LAME trong cả 6 cặp. Có 24 MP3 nhưng chỉ 6 trích đoạn. Không thay các tệp chính bằng cấu hình có điểm cao hơn.

Phép thử bổ sung sau khi biết kết quả thay một tùy chọn LAME trên cả 6 đoạn stereo. Có 5.653 trong 6.906 tiêu đề khung mang cờ mid/side ở mặc định. Khi tắt joint stereo, tất cả dùng trái/phải. Tỷ lệ giảm gộp từ V2 tăng từ 1,6937% lên 2,2096%. Trung bình chênh lệch từng cặp là +0,4444 điểm phần trăm. Cả 6 cặp tăng. Tổng dung lượng V3.3 giảm 334.616 byte khi đổi đầu vào, trong đó V2 cũng giảm 329.376 byte. Phần lợi tăng thêm so với V2 là 5.240 byte. Việc đổi bộ mã hoặc chế độ có thể thay đổi phân bổ bit và chất lượng âm thanh. Không nên chuyển mã các MP3 hiện có để nhận mức giảm này.

## Kiểm tra và quyết định tiếp theo

112 lượt giải mã của 4 cấu hình trên 28 MP3, 10 lượt phát triển và 18 lượt bổ sung đều khớp độ dài, SHA-256, so sánh trực tiếp và cmp. Đã kiểm tra lại băm và kích thước kho nén trên đĩa. Tạo lại 28 MP3 từ 10 nguồn cho đúng băm. Bản dựng portable từ thư mục sạch đọc và khôi phục đúng 10/10 tệp DX33 đóng gói trên Linux x86-64. Mốc khôi phục là MP3 đầu vào của từng phép đo. 12 kiểm thử tự động gồm kiểm tra dữ liệu hỏng, sai ngưỡng, thứ tự chạy, 65.536 mức tần số và 262.145 trạng thái điểm.

Đề xuất V3.4 đo chi phí từng nhóm quyết định tách theo khung mono, trái/phải và mid/side trên MP3 giữ nguyên. Đối chứng bằng cách bỏ riêng dự báo chéo kênh và riêng việc tách ngữ cảnh. Trước khi mở tập mới, kiểm tra xem phần lợi dự kiến trên tập phát triển có đủ bù khoảng cách dung lượng và chi phí CPU hay không. Giữ mốc 3% cùng hai giới hạn 3×. Chưa có bằng chứng cho thấy phân tách kênh sẽ đủ đạt 3%.
