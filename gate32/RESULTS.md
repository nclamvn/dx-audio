# Gate V3.2 · Biên bản ngày 25/12/2026

**Chưa đạt 3%.** Giữ V3.2 trên nhánh nghiên cứu. V3.2 tạo tệp nhỏ hơn V2 và V3.1b trên cả 10 bài. Tổng dung lượng giảm 2,5200% so với V2. Cần tiết kiệm thêm 87.583 byte để đóng Gate. Đạt yêu cầu về tính toàn vẹn, dự báo và thời gian CPU trung vị.

[Tiêu chí ban đầu](https://github.com/nclamvn/dx-audio/commit/89724b06c2c568fbf32cdd530120faf7ea15fcb0) · [Khóa mô hình và tập mới](https://github.com/nclamvn/dx-audio/commit/e1711a43a308142d6d058fb2ad09358319af76b8) · [Dự báo trước khi nén](https://github.com/nclamvn/dx-audio/commit/fde5950aa20dc55f718159c4bef38a3fb7e91a20) · [Bảng từng bài](tracks.csv)

## Kết quả trên cùng 10 tệp

| Phương án | Tổng byte lưu | Ít hơn V2 | Phần chênh với V3.2 |
|---|---:|---:|---:|
| MP3 gốc | 22.828.284 | | 5.040.681 |
| V2 nguyên bản | 18.247.444 | 0 | 459.841 |
| V3.1b E | 17.810.515 | 436.929 | 22.912 |
| Đối chứng 38 | 17.792.836 | 454.608 | 5.233 |
| V3.2, cấu hình 6 | **17.787.603** | **459.841** | 0 |
| Dung lượng lớn nhất để đạt 3% | 17.700.020 | 547.424 | −87.583 |

Mỗi tệp tính đủ cả đầu tệp, mã kiểm tra và bộ chọn cấu hình. V3.2 giảm 22,0809% từ MP3. Mức giảm trên V2 lấy tổng số byte tiết kiệm chia cho tổng dung lượng V2. Trung vị mức giảm từng bài chỉ là 1,7799%. Có 3/10 bài vượt ngưỡng 3%. Bỏ lần lượt một bài, tỷ lệ tổng dao động từ 2,1312% đến 2,8202%. Khoảng phân vị 95% khi lấy mẫu lại theo cặp bài là 1,4184% đến 3,7419% qua 20.000 mẫu với hạt giống 20261225. Đây là phân tích độ nhạy. Quyết định dựa trên tỷ lệ thực đo của toàn tập đã khóa.

| Bài | Giảm từ V2 | Lợi so với E, byte | Lợi nhờ nhóm chuẩn hóa, byte |
|---|---:|---:|---:|
| In the middle of nowhere, tệp 2 | 1,87% | 2.322 | 1.002 |
| 8bit Action Ending | 0,96% | 1.200 | −450 |
| Dark Rooms and Scary Things | 2,15% | 1.920 | 421 |
| Treasure Hunter | 1,24% | 965 | 717 |
| The Familiar City | 1,45% | 1.305 | 312 |
| With Me | 5,52% | 3.401 | 1.040 |
| Perces | 4,41% | 4.440 | 494 |
| It's not Undertale | 5,70% | 6.168 | 1.357 |
| Calm Music | 1,69% | 933 | 262 |
| Lust | 0,42% | 258 | 78 |

## Bất biến đem lại bao nhiêu?

Toàn bộ thay đổi từ V3.1b E tới V3.2 đem lại 22.912 byte, tương đương 0,1286% của E. Phần lớn chênh lệch với V2 đã có ở E. Khi giữ bộ hồi quy sai số và thay nhóm đặc trưng chuẩn hóa bằng độ lớn thô cùng mẫu số cố định, dung lượng tăng 5.233 byte. Phần lợi của nhóm này tương ứng 0,0294% đối chứng, dương trên 9/10 bài. Không cộng 5.233 vào 22.912. Chưa có bằng chứng tách riêng từng khóa hay tính mới học thuật.

Thử 56.454 cặp biến đổi cho khóa tỷ lệ và dấu, kể cả giá trị 0. Kiểm tra 16.384 lần cập nhật đối xứng khi đảo cực với mô hình thực. Không thấy sai lệch. Phát biểu bất biến giới hạn ở khóa và trạng thái đã thử. Xem [định nghĩa và cách đo](README.md).

Trên năm bài phát triển, cấu hình nhanh tiết kiệm 2.415 byte, chậm 4.359 byte và chọn theo sai số lịch sử 3.628 byte so với E. Thêm đặc trưng liên tục vào nhánh chậm nâng phần tiết kiệm lên 5.757 byte. Cắt thêm ngữ cảnh còn 5.205 byte. Chỉ cấu hình 6 được dùng để chấm V3.2. Xem [30 luồng phát triển](development.json).

## Vì sao mức lợi còn nhỏ?

Trong phép phân tích bổ sung sau khi khóa, bộ giải mã ghi lại dự báo RLS dài hạn và giá trị sau hiệu chỉnh tại 58.391.952 hệ số phổ được mô hình xử lý, gồm 33.512.933 hệ số khác 0. Sai số tuyệt đối trung bình giảm từ 2,0613 xuống 1,8205 đơn vị lượng tử đã chặn, tương ứng 11,68%. Trên các vị trí khác 0, tổng sai số tuyệt đối chia tổng độ lớn giảm từ 0,9824 xuống 0,8970. Tỷ lệ đoán đúng dấu chỉ tăng từ 57,40% lên 58,61%, tính nửa điểm nếu dự báo bằng 0. Cả 10 bài đều cải thiện hai chỉ số sau.

Dự báo gần giá trị thật hơn chỉ giúp nén khi bộ trộn gán xác suất cao hơn cho các ký hiệu thực. Chẳng hạn Lust giảm 10,34% sai số tương đối, nhưng tỷ lệ đoán đúng dấu chỉ từ 52,77% lên 53,00% và cả tệp chỉ lợi 258 byte so với E. Ngược lại, It's not Undertale tăng từ 65,67% lên 67,35% và lợi 6.168 byte. Ba bài vượt 3% đều có tỷ lệ đúng dấu sau hiệu chỉnh trên 64%. Bảy bài còn lại đều dưới 58%. Đây là quan sát hậu kiểm, chưa xác nhận một ngưỡng chọn mô hình cho bài mới.

## Thời gian, dự báo và tính nguyên vẹn

| Chỉ tiêu | Nén | Giải nén |
|---|---:|---:|
| Tổng giây CPU của V2 | 174,75 | 168,98 |
| Tổng giây CPU của V3.2 | 439,61 | 418,32 |
| Trung vị tỷ số CPU | 2,492× | 2,648× |
| P90 tỷ số CPU | 2,660× | 3,011× |
| Cao nhất | 2,974× | 3,505× |
| Trung vị tỷ số thời gian thực | 2,494× | 2,647× |
| Tốc độ V3.2 theo MB gốc mỗi giây CPU | 0,0519 | 0,0546 |

Đạt cả hai trần trung vị 3× do nhóm thực nghiệm chọn trước khi đo. Hai tệp giải nén quá 3× là With Me và Calm Music. P90 dùng hạng làm tròn lên. Mỗi cặp đo một lượt, đảo thứ tự theo thứ tự trong danh mục. Máy dùng chung, tối đa tám tác vụ và mỗi bộ mã dùng một tiến trình. Mỗi cột thời gian tính bằng tổng số giây CPU của các tác vụ. Thời gian cả lô có chạy song song sẽ khác. Các cấu hình biên dịch của V2 và V3.2 khác nhau. Kết quả so sánh hai bản dựng cụ thể.

Dự báo 17.787.403 byte, thực tế lớn hơn 200 byte. Sai lệch cùng chiều 14 đến 26 byte mỗi bài, lớn nhất 0,000956 điểm phần trăm đầu vào. Cả 10 đều dưới trần tính trước. Lượt dự báo mất 505,35 giây CPU, xấp xỉ 115% thời gian nén. Phép đo này chạy ở đợt riêng. Dự báo chi tiết phù hợp để kiểm tra ngân sách dung lượng cho cấu hình đã chọn. Giới hạn nén lý thuyết của từng tệp vẫn chưa xác định.

40 lượt khôi phục trên tập mới, 30 lượt trên tập phát triển và 10 lượt giải mã bổ sung trên bản dựng x86-64 chung đều trùng từng byte. Đối chiếu độ dài, SHA-256, phép so sánh trực tiếp và cmp. Các lượt bổ sung dùng cùng 10 tệp, không tăng cỡ mẫu độc lập. Có kiểm thử phá hỏng đầu tệp và tải nén ở lớp kiểm tra toàn vẹn. Chưa thử giải mã trên ARM.

## Giới hạn và đề xuất

Mẫu gồm 10 MP3 stereo, 128 đến 320 kb/s, 9 bản 44,1 kHz và 1 bản 48 kHz. Tất cả đến từ 10 tài khoản công bố CC0 trên OpenGameArt, khác tên tài khoản và SHA-256 so với 44 tệp công khai cũ. Tách theo người đăng và mã tệp không bảo đảm độc lập về nguồn âm thanh. Không xác định được bộ mã gốc cho mọi bài. Chưa đủ cơ sở suy rộng ra kho nhạc có lời. Kết quả V3.1b trên 14 bài cũ dùng tập khác nên không thể dùng trực tiếp để xếp hạng.

**Hướng V3.3 đề xuất.** Tách chi phí theo bit dấu, quyết định có bằng 0 và các ngưỡng độ lớn. Thử bộ trộn có thể quay về xác suất của E khi tổng chi phí dự báo gần đây tăng, dùng duy nhất ký hiệu đã giải mã. Đo mức lợi theo log-loss và số byte thật sau mọi chi phí. Ưu tiên kiểm tra trên các đoạn dự báo dấu yếu. Đóng băng trước một tập mới có giọng hát, mono và nhiều bộ mã. Không dùng lại 10 bài này để chốt mục tiêu 3%.
