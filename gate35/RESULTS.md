# Nghiệm thu Gate V3.5 · 25/12/2026

**Dừng họ mô hình đã thử và giữ V3.3 cấu hình 44.** Ước lượng sau chi phí trên 10 tệp chính là **61.260 bit** (khoảng 7.658 byte), đạt **5,93%** yêu cầu. Còn thiếu khoảng **971.684 bit**. Cận trên số học khi ưu ái họ mô hình đã khóa đạt khoảng **130.187 bit**. Không chuyển sang viết bộ nén. Chưa có kích thước vật lý hoặc kết quả CPU cho V3.5.

## 1. Mốc quyết định

Trên 10 MP3 nguyên tệp có tổng 17.858.878 byte, V2 chiếm 13.187.038 byte và V3.3 chiếm 12.917.981 byte, giảm 2,0403% so với V2. Mốc giảm ít nhất 3% tương ứng tối đa 12.791.426 byte. V3.3 cần giảm thêm 1.012.440 bit. Con số 1.032.944 bit ban đầu dùng V3.4 ở 12.920.544 byte. Giữ đúng yêu cầu cao hơn 20.504 bit khi đổi mốc sang V3.3. Khi ấy cần đạt tối đa 12.788.863 byte, tức giảm thêm 0,99952% so với V3.3.

[Khóa tiêu chí và danh sách mẫu](https://github.com/nclamvn/dx-audio/commit/aabe2032c8961e05a7ff9e12a5851fa9054fe16d) · [Khóa phép đo](https://github.com/nclamvn/dx-audio/commit/b1db76dea27967b2ae4d5067cfd9895f2de7987f) · [Sửa giới hạn bộ đọc](https://github.com/nclamvn/dx-audio/commit/b6bf01066aa0d007bbd8a25c47145b5c2249ff86) · [Số đo và kiểm tra tuần tự](https://github.com/nclamvn/dx-audio/commit/63210d090b693d1d6a1754cf3f836f37c59f9f5f)

| Chỉ tiêu | 10 bài chính | 8 bài kiểm tra chéo |
|---|---:|---:|
| Dung lượng V3.3 thực tế, byte | 12.917.981 | 7.836.303 |
| Hệ số được chấm | 43.797.560 | 27.321.903 |
| Quyết định nhị phân | 129.612.081 | 77.541.701 |
| Mục tiêu theo cùng tỷ lệ, bit | 1.032.944 | 626.604,28 |
| Tiết kiệm ước lượng trước dự phòng, bit | 85.938,11 | 40.321,83 |
| Dự phòng, bit | 24.678 | 15.282 |
| Tiết kiệm ròng ước lượng, bit | **61.260,11** | **25.039,83** |
| Giảm so với V3.3 | 0,05928% | 0,03994% |
| Số tệp có lợi ròng | 8/10 | 8/8 |
| Cận trên ưu ái, bit | 130.187,21 | 56.238,35 |
| Kết luận | Không đạt | Không đạt |

Độ dài 32 được chọn bằng tổng số bit ròng trên nhóm chính. Giữ nguyên khi kiểm tra chéo. Đặt lại mọi trạng thái ở đầu mỗi bài. Không cộng hai nhóm. Chi phí dự phòng gồm 128 bit mỗi tệp và phần làm tròn số học dự trù theo thang xác suất của V3.3. Khoản sau là 23.398 bit trên nhóm chính và 14.258 bit trên nhóm kiểm tra chéo. Ngay cả khi miễn toàn bộ dự phòng, mức 85.938 bit vẫn thấp hơn ngưỡng. Chưa có bảo đảm về sai số của một bộ mã hóa tương lai.

## 2. Cụm trùng có giá trị bao nhiêu?

| Hệ số mỗi cụm | Tổng cụm chính | Trùng dạng | Bit V3.3 trong cụm trùng | Ròng chính, bit | Ròng kiểm tra chéo, bit |
|---:|---:|---:|---:|---:|---:|
| 4 | 10.976.264 | 29,78% | 9.822.121 | 27.923 | 6.722 |
| 8 | 5.511.362 | 11,99% | 1.371.175 | 32.204 | 11.001 |
| 16 | 2.778.990 | 6,53% | 310.926 | 52.686 | 18.030 |
| 32 | 1.410.880 | 4,04% | 88.396 | 61.260 | 25.040 |

Với cụm 4, có 3.268.890 lần trùng dạng nhưng chỉ 909.696 cụm trùng chứa ít nhất hai hệ số khác 0. Các cụm đơn giản xuất hiện dày và V3.3 thường đã dự đoán được chúng. Muốn dùng một bản sao phải trả giá chọn tham chiếu, hướng, dấu và biên độ cùng tổn thất ở các lần đoán sai. Khi thử riêng nhánh sao chép dạng ở độ dài 4, dự báo tốn thêm 1.363 bit trước dự phòng. Cột chi phí V3.3 trong cụm trùng là chẩn đoán. Phần ròng còn sử dụng các nhánh khác trên cả cụm không trùng.

| Nhánh thử riêng ở độ dài 32 | Bit trước dự phòng trên 10 bài | Bit trước dự phòng trên 8 bài |
|---|---:|---:|
| Dạng nguyên thủy | 11.369 | −63 |
| Vị trí khác 0 | 7.027 | −257 |
| Quan hệ dấu | 4.713 | 243 |
| Hiệu chỉnh theo thời gian | 48.317 | 25.623 |
| Hiệu chỉnh theo tần số | 22.360 | 7.448 |
| Hiệu chỉnh liên kênh | 50.559 | 21.894 |

Ba nhánh khớp dạng trực tiếp đem lại rất ít trên mẫu kiểm tra chéo. Hai nhánh hiệu chỉnh theo thời gian và liên kênh giữ được tín hiệu ở cả hai nhóm. Các cột thử riêng có phần dự báo trùng nhau nên không cộng các hàng. Trên nhóm chính, Le Baguette, Amazing Grace và And Just Like That đóng góp 76,65% tổng ròng. City Run và Strange-down-complex lần lượt âm khoảng 219 và 802 bit sau dự phòng.

## 3. Cận trên và phạm vi bác bỏ

Xét cụm nguyên có dấu x sau khi chặn độ lớn ở 15. Khi x khác 0, chia x cho ước chung lớn nhất của trị tuyệt đối các phần tử rồi định hướng sao cho phần tử khác 0 đầu tiên dương. Mọi bội vô hướng khác 0 còn nguyên đều cho cùng đại diện vì thừa số chung bị khử. Hai đại diện bằng nhau cũng cho hai vectơ tỷ lệ hữu tỉ. Cụm 0 được xử lý riêng. Đảo thứ tự và hai lựa chọn dấu ở vị trí chẵn, lẻ được lấy trung bình theo tiên nghiệm. Các phép biến đổi cho cùng kết quả được cộng xác suất. Các lựa chọn bất khả thi do bảng MP3 làm mất khối lượng xác suất. Cận chỉ áp dụng cho cách phân bổ đã khóa này.

Với cụm i và mô hình j, dùng tỷ số xác suất Rᵢⱼ so với V3.3 trên cùng lịch sử giải nén. Giữ các phần mở rộng và luồng khác nguyên vẹn. Mỗi ngữ cảnh dùng trung bình Bayes trên 37 phương án. Tổng log của dự báo tuần tự bằng log của trung bình các tích xác suất do triệt tiêu các mẫu số cập nhật hậu nghiệm.

Gọi L(w) là tổng log₂(w·Rᵢ) trong một ngữ cảnh có n cụm. Với w dương và u bất kỳ trong đơn hình, tính lõm của log cho

    L(u) − L(w) ≤ n log₂[(1/n) Σᵢ (u·Rᵢ)/(w·Rᵢ)]
                 ≤ n log₂ maxⱼ [(1/n) Σᵢ Rᵢⱼ/(w·Rᵢ)].

Bất đẳng thức thứ hai dùng tính tuyến tính theo u. Mỗi vòng lặp cho một cận hợp lệ kể cả khi chưa hội tụ. Cho phép chọn trọng số cố định riêng cho từng ngữ cảnh trên từng tệp sau khi biết đáp án, chọn độ dài tốt nhất riêng từng tệp và miễn toàn bộ phí báo các lựa chọn. Trong họ này, giá trị tốt nhất trên 10 tệp nằm giữa 118.056,62 và 130.187,21 bit theo phép tính số thực dấu phẩy động. Đã cộng biên 1 bit mỗi tệp vào cận trên, chưa chứng nhận bằng số học khoảng. Miễn thêm toàn bộ chênh lệch dương giữa kích thước thực V3.3 và chi phí lý tưởng mọi ký hiệu cũng chỉ đưa ước lượng ưu ái lên 143.205,68 bit.

Kết luận giới hạn ở bảy phân phối đã chốt, 128 ngữ cảnh và một độ dài cho mỗi tệp. Bộ chọn thay đổi theo từng cụm, phân hoạch khác, phép chuẩn hóa khác hoặc mô hình mới có thể nằm ngoài cận. Không suy ra giới hạn nén phổ quát của MP3.

## 4. Kiểm tra chéo và nghiệm thu kỹ thuật

- Mười bài chính được dùng lại từ Gate V3.4. Tám tệp bổ sung được chốt theo hạng 1 tính từ 0 dưới ngưỡng 2.000.000 byte trong [cùng cây FreePD](https://github.com/0lhi/FreePD/tree/cf011c7016595833b550a88ff127f089188b25f8) theo quy tắc V3.4. Đối chiếu SHA-256 với các danh mục trước. Không trùng tệp, chưa loại trừ bản thu khác của cùng tác phẩm. Mẫu nhỏ, stereo và cùng nguồn.
- Đọc lại đủ 18 kho qua bản quan sát và giải nén độc lập lần nữa bằng V3.3 nguyên bản từ ZIP đã đóng gói. Hai lượt đều khớp từng byte trên tổng 28.601.795 byte nguồn. Kiểm tra độ dài, SHA-256, so trực tiếp và cmp. Cả 162 biến thể hỏng đều bị từ chối. Tệp new-comedy có cảnh báo FFmpeg “invalid new backstep -1” và mã thoát 0. Giữ nguyên tệp. Tạm bỏ riêng tệp này để xét độ nhạy cho mức giảm 0,03792% trên bảy bài.
- Lần lượt bỏ từng bài khi giữ cụm 32 cho tỷ lệ ròng 0,04906% đến 0,06698% trên nhóm chính và 0,02988% đến 0,04877% trên nhóm kiểm tra chéo. Không lần nào đạt mục tiêu, kể cả theo cận trên. Đây là kiểm tra độ nhạy trên mẫu đã đo.
- Tái hiện điểm 32 theo thứ tự từng cụm với bộ gộp khác trên cùng xác suất, chênh lệch lớn nhất dưới 0,000001 bit mỗi tệp. Đã đối chiếu số sự kiện và tổng chi phí ở đủ 72 dòng. Năm bộ thử hồi quy đạt. Kiểm tra thêm 5 × 961 đầu ra rời rạc, 20 chuỗi cập nhật và 18.480 điểm trọng số dưới trình kiểm tra hành vi không xác định của C++. Bản dựng portable từ cây mã sạch khớp mọi trường quan sát và cả bốn hàng số liệu trên new-zoned.
- [Sai sót ban đầu ở bộ đọc](ERRATA.md) đã được sửa và chạy lại toàn bộ. Thang xác suất 65.536 áp dụng cho quyết định nhị phân. Khi tính dự phòng cho cả tệp, dùng đỉnh thực đo của mọi luồng, kể cả 107.857 trên new-horror.

## 5. Hướng tiếp theo

Phần ngoài 85.977.572 bit dự báo hệ số đã chấm còn khoảng 17.353.258 bit chi phí lý tưởng. Nếu chỉ khai thác phần này, cần giảm ít nhất 5,95% trước khi tính thêm chi phí. Nên tách chi phí theo trường điều khiển, hệ số tỷ lệ, bit mở rộng và dữ liệu phụ rồi đo lại phần còn dự báo được. Tổng chi phí của một trường chưa cho biết bao nhiêu bit có thể lấy lại. Giữ cùng điều kiện tiền kiểm trước khi đầu tư viết bộ nén.
