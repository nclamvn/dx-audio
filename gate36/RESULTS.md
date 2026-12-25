# Biên bản nghiệm thu tiền kiểm V3.6 · 25/12/2026

**Đạt tiêu chí tiền kiểm trên MP3 nguyên tệp.** Giữ V3.3 cấu hình 44 làm mốc. Trên 10 bài chính, phép đo ước tính tiết kiệm ròng **1.399.455 bit**, cao hơn mục tiêu 366.511 bit. Tám bài đối chiếu cũng đạt yêu cầu quy đổi theo dung lượng. Nếu giữ nguyên cách mã hóa dữ liệu đầu và cuối tệp, cả hai nhóm đều hụt ngưỡng. Kết quả cho phép chuyển sang thử bộ nén thực ở một gate riêng. Chưa có kho nén V3.6, phép kiểm tra khôi phục V3.6 hay số đo CPU V3.6.

[Khóa tiêu chí](https://github.com/nclamvn/dx-audio/commit/053782658fa71bfab45f6e521e007176c230ba43) · [Gắn công cụ quan sát](https://github.com/nclamvn/dx-audio/commit/7cd6f4c2a89cf852a55a3c73e8f783dbb1404f83) · [Khóa phép chấm](https://github.com/nclamvn/dx-audio/commit/7b40a10f2f9215cc04038a101861961d739adc6a) · [Số đo và kiểm tra tuần tự](https://github.com/nclamvn/dx-audio/commit/1bf5692e4f1e74f1164f9073b4c332d4c8f9ed13)

## 1. Quyết định theo đề cương

| Chỉ tiêu | 10 bài chính | 8 bài đối chiếu |
|---|---:|---:|
| MP3 gốc, byte | 17.858.878 | 10.742.917 |
| V3.3 đã đo, byte | 12.917.981 | 7.836.303 |
| Chi phí lý tưởng ngoài phần V3.5, bit | 17.353.257,85 | 12.795.482,10 |
| Ngưỡng, bit | 1.032.944 | 626.604,28 |
| Tiết kiệm trước dự phòng, bit | 1.424.133,15 | 732.099,49 |
| Dự phòng, bit | 24.678 | 15.282 |
| **Tiết kiệm ròng ước lượng, bit** | **1.399.455,15** | **716.817,49** |
| Dư so với ngưỡng, bit | 366.511,15 | 90.213,22 |
| Giảm thêm so với V3.3 | 1,35417% | 1,14342% |
| Tệp có lợi ròng | 10/10 | 8/8 |
| Tệp vượt riêng 0,99952% | 5/10 | 5/8 |
| Khi giữ nguyên hai vùng đầu và cuối, bit ròng | 979.292,47 | 504.166,74 |
| Khi giữ nguyên hai vùng, bit thiếu | 53.651,53 | 122.437,54 |

Từ mốc V3.3, mục tiêu là giảm thêm 129.118 byte, tương ứng tối đa 12.788.863 byte. Quy đổi từ số bit ước lượng cho khoảng 12.743.049 byte ở nhóm chính, tức giảm khoảng 3,3669% so với V2 thực đo 13.187.038 byte. Kết quả chỉ là quy đổi để lập kế hoạch. Không cộng phần tiết kiệm V3.5. Ngưỡng 1.032.944 bit độc lập với việc V3.3 chỉ cần giảm 1.012.440 bit để đạt 3% so với V2.

## 2. Kiểm kê 17,35 triệu bit

V3.3 có 103.330.829,53 bit chi phí lý tưởng của mọi quyết định số học trên 10 bài. Trừ 85.977.571,68 bit của phần hệ số có dấu đã chặn độ lớn ở 15, còn 17.353.257,85 bit. Phần chênh 13.018,47 bit giữa dung lượng vật lý và mọi chi phí lý tưởng được giữ ngoài nguồn tiết kiệm. Mỗi chuỗi thoát và ký hiệu cuối cùng của một lần đọc được gom lại thành một chi phí. Tổng cộng có 17.328.356 quyết định số học ngoài phần cũ, tương ứng 17.199.330 ký hiệu logic. Sai lệch khi cộng lại từ 32 trường so với hiệu hai tổng dưới 0,001 bit trên nhóm chính.

| Nhóm trường | Chi phí gốc, bit | Tiết kiệm trước dự phòng, bit | Tỷ lệ trong nhóm | Tiết kiệm trên 8 bài, bit |
|---|---:|---:|---:|---:|
| Bit mở rộng của hệ số lớn | 10.217.080 | 164.331 | 1,61% | 66.763 |
| Dữ liệu đầu và cuối tệp | 2.603.623 | 420.163 | 16,14% | 212.651 |
| Phân vùng và lựa chọn bảng Huffman | 1.963.676 | 393.334 | 20,03% | 258.124 |
| Hệ số tỷ lệ | 1.896.472 | 305.717 | 16,12% | 129.592 |
| Điều khiển khung, độ lợi và cờ | 605.232 | 111.571 | 18,43% | 49.673 |
| Bit chèn và dữ liệu phụ | 67.174 | 29.018 | 43,20% | 15.297 |

Các ô làm tròn độc lập. Bit mở rộng còn mang thông tin về hệ số lớn. Thuật ngữ “ngoài phần hệ số” ở đây chỉ phần ngoài phép chấm hệ số đã giới hạn của V3.5. Dữ liệu đầu và cuối tệp là các khối byte do hàm đọc thẻ của V3.3 xử lý, có thể gồm ID3 hoặc dữ liệu khác. Chưa phân loại chúng theo nội dung. Không bỏ hay thay đổi byte nào trong tệp.

**Phát hiện có ích cho triển khai.** Ba trường mở rộng chiếm 58,88% chi phí nhưng chỉ đóng góp khoảng 11,54% tiết kiệm trước dự phòng. Riêng phân vùng, bảng Huffman và hệ số tỷ lệ đóng góp khoảng 699.051 bit. Dữ liệu hai đầu đóng góp 29,50% mức tiết kiệm trước dự phòng trên nhóm chính và 29,05% trên nhóm đối chiếu. Khi giữ các khoản khác cố định, cần giữ được khoảng 12,77% và 57,58% lợi ích của hai vùng này để đạt ngưỡng tương ứng.

## 3. Phép đo và các kiểm soát

- Mỗi trường dùng bảng ký hiệu đã biết từ trạng thái bộ giải mã. Hai cách sắp thứ tự là nhãn gốc và thứ hạng theo khoảng cách đến giá trị tham chiếu nhân quả. Phép xếp hạng bảo toàn thứ tự khoảng cách khi cùng tịnh tiến và không gặp biên. Đã kiểm tra tính song ánh trên 8.087.664 trường hợp. Biên bảng ký hiệu có thể làm thay đổi thứ hạng.
- Mỗi cách sắp dùng hai dự báo xác suất nhị phân. Một dự báo phối hợp 32 ngữ cảnh bằng hồi quy logistic cập nhật tuần tự và một dự báo làm trơn tần suất theo cấp. Bốn mô hình này cùng với V3.3 tạo ra 31 cách phối hợp đã khóa. Trung bình Bayes theo tiền tố tính cả giá chọn mô hình. Các phương án thử riêng có thể dự báo trùng quyết định nên không cộng kết quả.
- [Chứng minh trong LOCK.md](LOCK.md) cho cận trên của mọi hỗn hợp lồi có trọng số cố định riêng theo tệp và ngữ cảnh đã khóa, cho phép biết trước toàn bộ đáp án. Cận lần lượt khoảng 1.480.743 và 773.459 bit trước dự phòng. Đây là cận số dấu phẩy động cho họ dự báo đang xét. Quyết định dùng ước lượng tuần tự sau dự phòng.
- Mỗi tệp chịu 128 bit dự phòng cộng chi phí làm tròn dự trù theo quy tắc V3.5 trên toàn bộ V3.3. Chưa có bảo đảm về chi phí thực tế khi thay đổi bộ mã hóa. Phép tính kiểm tra thêm sau khi khóa dùng tổng tần số S = 65.536. Với bảng A nhãn, gán mỗi nhãn tần số 1 + floor((S − A)p), sau đó phân phối số đếm còn dư theo quy ước chung. Mỗi xác suất mới ít nhất bằng (1 − A/S)p. Chi phí tăng do riêng bước này tối đa là tổng −log₂(1 − A/S), khoảng 5.601,42 và 5.102,75 bit. Nếu trừ thêm cả khoản này thì hai nhóm vẫn dư 360.909,73 và 85.110,47 bit. Điều kiện là cả hai phía tái lập chính xác cùng phân phối lý tưởng trước khi làm tròn. Sai số cập nhật mô hình số nguyên, thời gian xử lý và chi phí của định dạng thật chưa được kiểm chứng.
- Bỏ lần lượt từng tệp và giữ nguyên ngưỡng theo tỷ lệ cho khoảng 1,1924% đến 1,4557% trên nhóm chính và 1,0388% đến 1,2525% trên nhóm đối chiếu. Đây là kiểm tra độ nhạy. Cả 18 tệp stereo đều từng xuất hiện ở V3.5, cùng nguồn FreePD. Phân bổ chi phí gốc của nhóm chính đã được xem trước khi khóa mô hình. Tệp new-comedy có cảnh báo FFmpeg ở V3.5 và vẫn được giữ nguyên.

## 4. Bằng chứng nghiệm thu

- [18 kho DX33 cấu hình 44](reproduction.txt) được tái tạo bằng bản dựng portable từ cây mã sạch và đối chiếu từng byte với bản gốc. Bản quan sát giải mã 18 kho, khớp 28.601.795 byte MP3 qua kiểm tra độ dài, SHA-256, so trực tiếp và cmp. [162 kho hỏng](rejections.txt) đều bị V3.3 từ chối.
- [Phép tính thứ hai](replay.csv) che giá trị đích và chi phí tham chiếu khỏi bước tạo đặc trưng, chỉ cung cấp quyết định nhị phân sau dự báo. Chuẩn hóa hậu nghiệm ở từng ký hiệu thay cho gộp tích theo cả ngữ cảnh. Sai lệch lớn nhất 2,61 × 10⁻⁸ bit trên 576 dòng. Hai đường tính dùng chung đặc trưng và không tự loại trừ được sai sót chung trong cách trích xuất. Đã kiểm tra thứ tự ngay tại các điểm đọc trong bộ giải mã.
- Sáu bộ kiểm thử hồi quy đạt. Kiểm tra C++ có bật bộ phát hiện hành vi không xác định, gồm hai cây quyết định, tổng khối lượng xác suất, 20 chuỗi cập nhật và 20.020 bộ trọng số. Dựng sạch và tái tạo dấu vết cùng cả 32 dòng số liệu trên mỗi tệp comedy và new-zoned.

## 5. Gate tiếp theo đề xuất

Thử bộ nén tối giản trước. Chỉ phối hợp V3.3 với nhánh logistic trên nhãn gốc đã cho ước lượng ròng khoảng 1.379.880 và 707.101 bit. Việc bỏ các nhánh khác có thể giảm chi phí CPU, cần đo trực tiếp. Giữ V3.3 làm đối chứng và khóa tập dữ liệu mới từ nguồn khác trước khi thử. Tách các bản có ít dữ liệu đầu cuối để kiểm tra mức phụ thuộc vào thẻ. Đo byte thực sau đóng gói, kiểm tra khôi phục từng byte và áp lại trần CPU 3 lần của từng chiều so với V2. Chỉ công nhận mức giảm 3% sau khi kiểm chứng bằng tệp vật lý.
