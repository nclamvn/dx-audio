# Gate V3.4 · Biên bản nghiệm thu ngày 25/12/2026

**Gate còn mở.** Mười MP3 nguyên tệp được nén từ 17.858.878 xuống 12.920.544 byte, giảm 27,6520%. So với tổng V2 trên chính mười tệp, V3.4 giảm 2,0209%. Để đạt 3% cần giảm thêm 129.118 byte. Tất cả 20 số đo CPU theo cặp đều trong ngưỡng 3×. Trên cùng các tệp, V3.3 nhỏ hơn V3.4 ở 7/10 bài và nhỏ hơn 2.563 byte khi tính gộp. Giữ V3.3 làm mốc tiếp theo. Khôi phục khớp từng byte ở 60 lượt giải mã.

## Quy tắc và phạm vi

- [Khóa tiêu chí và danh sách mẫu](https://github.com/nclamvn/dx-audio/commit/a5b9fff8c132c2ebbd07b9b5e65b0774d912ef54) trước khi chạy DX trên mẫu mới. [Khóa mô hình](https://github.com/nclamvn/dx-audio/commit/3de9c1f2391ea5fd97579e994b852b6a5b5ac139) trước khi tính dự báo. [Nhật ký dự báo](https://github.com/nclamvn/dx-audio/commit/f3c324d56aa7195de3e57b569651ac591df83e1d) lưu kết quả của lượt chỉ tính chi phí hoàn tất trước khi nén. [Phép đo chính](https://github.com/nclamvn/dx-audio/commit/b8ff5d902a071ab19063947a85058cacd33b8f4a) tách khỏi các đối chứng.
- Chọn trước một bản theo quy tắc cố định ở mỗi nhóm của [kho FreePD](https://github.com/0lhi/FreePD/tree/cf011c7016595833b550a88ff127f089188b25f8). Cả 10 bản đúng hạng đầu, không thay bài. Giữ nguyên metadata, ảnh bìa và luồng MP3. Đã đối chiếu từng tệp với mã định danh trong cây Git. SHA-256 của 10 tệp mới đều khác 88 tệp cũ được liệt kê trong inputs.py. Chưa loại trừ trường hợp cùng nhạc được ghi hoặc mã hóa khác.
- Tổng thời lượng khoảng 11,47 phút. Có 12.575 khung trái/phải và 14.705 khung mid/side. Tập nghiêng về MP3 ngắn, stereo, cùng một nguồn. Không dùng mẫu riêng của người dùng. Không suy rộng tỷ lệ cho mono hoặc mọi bản thu thương mại.
- Trên 5 đoạn stereo cũ dùng phát triển, cấu hình 11 tiết kiệm 204 byte so với V3.3. Chọn cố định cấu hình 11 cho cả 10 bài mới. Không dùng kết quả từng bài để điều chỉnh cấu hình.

## Kết quả chính và đối chứng

Ngưỡng tối đa là floor(0,97 × 13.187.038) = 12.791.426 byte. Điểm chính tính trên tổng dung lượng của các kho nén có cả phần đầu. Trung vị mức giảm từng bản là 1,6227%. Có 1/10 bài đạt 3%. Bỏ lần lượt mỗi bài, tỷ lệ gộp thay đổi từ 1,5611% đến 2,2038%. Kết luận không đổi. Đây là phân tích độ nhạy.

| Đối chứng | Tổng byte | Byte bớt khi dùng V3.4 | V3.4 nhỏ hơn | Bằng | V3.4 lớn hơn |
|---|---:|---:|---:|---:|---:|
| V2 | 13.187.038 | +266.494 | 10 | 0 | 0 |
| V3.3 | 12.917.981 | -2.563 | 3 | 0 | 7 |
| Tắt cả hai | 12.928.649 | +8.105 | 7 | 0 | 3 |
| Tắt dự báo mới | 12.924.946 | +4.402 | 6 | 0 | 4 |
| Tắt tách chế độ | 12.927.657 | +7.113 | 6 | 4 | 0 |

So với V3.3, V3.4 tăng 2.563 byte trên tổng 12.917.981 byte. Bật cả hai thay đổi giúp tiết kiệm 8.105 byte so với tắt cả hai. V3.4 lấy V3.2 làm nền và thay phần hiệu chỉnh bổ sung của V3.3 bằng mô hình liên kênh. Khoảng cách với V2 bao gồm các cải tiến từ những phiên bản trước.

| Bản thu | Khung M/S | V2 | V3.4 | Giảm từ V2 | Δ V3.3 | Δ dự báo | Δ tách |
|---|---:|---:|---:|---:|---:|---:|---:|
| Busybody | 95,8% | 1.425.139 | 1.398.970 | 1,8362% | -891 | -370 | +362 |
| Backbeat | 0,0% | 850.438 | 843.220 | 0,8487% | +151 | +895 | 0 |
| Battle Ready | 87,5% | 1.278.570 | 1.260.554 | 1,4091% | -691 | -207 | +371 |
| Nightmare | 0,0% | 1.541.837 | 1.523.435 | 1,1935% | -342 | +197 | 0 |
| Dark Hallway | 65,2% | 1.443.225 | 1.425.769 | 1,2095% | -223 | +215 | +562 |
| Amazing Grace | 57,4% | 1.306.165 | 1.225.140 | 6,2033% | +705 | +1.672 | +3.512 |
| City Run | 0,0% | 1.224.173 | 1.221.317 | 0,2333% | -129 | +31 | 0 |
| And Just Like That | 91,6% | 1.803.085 | 1.767.228 | 1,9886% | -2.362 | -737 | +608 |
| Le Baguette | 18,0% | 1.568.097 | 1.524.053 | 2,8088% | +1.599 | +2.982 | +1.698 |
| Strange-down-complex | 0,0% | 746.309 | 730.858 | 2,0703% | -380 | -276 | 0 |

Các cột Δ tính bằng byte, lấy dung lượng đối chứng trừ V3.4. Số âm là mức tăng. Δ dự báo so với tắt dự báo chéo mới khi vẫn tách chế độ. Δ tách so với gộp hai chế độ khi vẫn bật dự báo. Hai cột đo tác động có điều kiện. Không cộng chúng để suy ra lợi ích chung.

## Phần lợi của từng thay đổi

1. Khi giữ cơ chế tách chế độ, bật dự báo chéo mới làm dung lượng giảm 4.402 byte. Khi gộp chế độ, bật dự báo chéo làm dung lượng giảm 992 byte.
2. Khi giữ dự báo chéo, tách chế độ làm dung lượng giảm 7.113 byte. Khi tắt dự báo chéo mới, tách chế độ làm dung lượng giảm 3.703 byte.
3. Hiệu giữa hai mức tiết kiệm có và không có yếu tố còn lại là +3.410 byte. Con số này đo tương tác của hai thay đổi trên tập hiện tại.
4. Nhóm 4 tệp thuần trái/phải giảm 1,0069% so với V2. Nhóm 6 tệp có cả mid/side giảm 2,5222%. Trong nhóm thuần trái/phải, bật hay tắt tách chế độ cho cùng nội dung nén bên trong ở cả hai trạng thái dự báo, đúng như thiết kế. So sánh giữa hai nhóm không giữ cố định bản thu.

Trên kênh thứ hai, chi phí lý tưởng trung bình của quyết định dấu là 0,62865 bit ở trái/phải và 0,83512 bit ở mid/side. Đây là chi phí sau dự báo của cấu hình 11. Không dùng chúng để suy ra phần còn có thể nén. Trong forecast.json, nhãn lr_0 là chi phí kênh thứ nhất gộp chung do cách lõi cũ đặt cờ. [Bảng quyết định](decisions.csv) tách rõ trường hợp đó bằng nhãn pooled. Kích thước kho nén được đo độc lập với cách đặt nhãn.

## CPU và dự báo trước khi nén

| Chiều | V2 giây | V3.4 giây | Tỷ số tổng | Trung vị | P90 | Cao nhất |
|---|---:|---:|---:|---:|---:|---:|
| CPU nén | 125,410 | 289,431 | 2,308× | 2,322× | 2,497× | 2,523× |
| CPU giải nén | 126,030 | 297,147 | 2,358× | 2,498× | 2,715× | 2,982× |
| Thời gian thực nén | 125,812 | 289,775 | 2,303× | 2,318× | 2,504× | 2,519× |
| Thời gian thực giải nén | 126,408 | 297,498 | 2,353× | 2,496× | 2,722× | 2,963× |

Tổng giây là tổng thời gian mỗi tệp. P90 dùng thứ hạng gần nhất. Mỗi cặp V2 và V3.4 được ghim cùng một CPU logic 7 hoặc 8, luân phiên thứ tự. Chọn hai lõi này từ kiểm tra trên dữ liệu phát triển vì thời gian của các lõi khác dao động lớn. Không chạy đối chứng song song với đợt đo chính. Linux x86-64, Intel Xeon Platinum 8573C, GCC 14.2, Python 3.12. V2 giữ cách dựng gốc. V3.4 dùng -O3 -march=x86-64-v4 -mprefer-vector-width=512 -mtune=sapphirerapids -ffp-contract=off. Số liệu đo một lượt, gồm cả chi phí cách dựng. Cần đo lại trên máy đích trước khi cam kết thời gian.

Dự báo gộp 12.920.391 byte, thấp hơn thực tế 153 byte. Có 10/10 bài trong trần dự báo. Lỗi lớn nhất 19 byte và 0,001057 điểm phần trăm dung lượng đầu vào, dưới 0,02. Lượt dự báo chi tiết mất 468,73 giây CPU trên một nhóm lõi khác. Không cộng lượt này vào CPU của đường nén trực tiếp. Đây là cách dự trù dung lượng phụ thuộc cấu hình.

## Kiểm tra tính toàn vẹn

Mỗi kho được giải mã bằng tiến trình native riêng. Cả 60 lượt đều khớp độ dài, SHA-256, so sánh trực tiếp và cmp với MP3 nguồn. Đối chiếu lại 60 tệp trên đĩa với nhật ký và đầu tệp. Bản dựng portable từ cây mã sạch khôi phục đúng 1.931.390 byte của Le Baguette lấy từ gói bàn giao trên Linux x86-64. Chưa thử trên Apple Silicon. Bộ đọc từ chối 90 trường hợp sửa, cắt hoặc nối dữ liệu, chín trường hợp trên mỗi tệp DX34. Đây là kiểm tra lỗi thường gặp. Chưa có thẩm định với dữ liệu tùy ý từ mạng.

Các phép kiểm thử bao gồm 100.000 tình huống số nguyên của khóa tương quan, tỷ lệ và phép đổi dấu. Kiểm tra ở 576 vị trí cho thấy thay đổi hệ số chưa đọc trên kênh thứ hai không làm thay đổi đầu vào và dự báo mới trong trường hợp đã thử. Công thức cùng giới hạn nằm trong [README](README.md).

## Phân tích bổ sung sau nghiệm thu

Giả sử biết trước cấu hình tạo kho nhỏ nhất cho từng bài trong sáu phương án đã đo và có thể chọn miễn phí. Tổng tốt nhất là 12.915.526 byte, tiết kiệm thêm 5.018 byte so với V3.4. Mức giảm gộp từ V2 là 2,0589%, còn thiếu 124.100 byte. Đây là giới hạn trong sáu kho nguyên tệp đã đo, không giới hạn các mô hình khác hoặc lựa chọn theo từng vùng.

Để chạm 3% còn phải giảm 1.032.944 bit thực. Nếu toàn bộ phần giảm đến từ 62.892.793 quyết định nhị phân đã đếm trên kênh thứ hai, trung bình mỗi quyết định cần tiết kiệm 0,01642 bit với mọi chi phí khác giữ nguyên. Nếu chỉ khai thác dấu thì yêu cầu là 0,08925 bit mỗi dấu. Đây là mức cần đạt, chưa phải ước lượng lượng dư thừa còn tồn tại.

Trước khi mở tập mới, nên đo lợi ích ròng của dự báo theo cụm hệ số trên dữ liệu phát triển. Tính cả chi phí báo hiệu và thời gian giải mã. Chỉ có cơ sở đầu tư tiếp khi mức lợi dự kiến đủ bù khoảng cách còn thiếu. Giữ nguyên mốc 3% và giới hạn CPU 3×.
