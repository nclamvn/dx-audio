# Gate V4.0 · Tách DX-Core

**Đạt tiêu chí kiến trúc và tái lập.** Đã dừng phát triển âm thanh ở V3.6. Mốc tệp nén thực cuối cùng vẫn là V3.3 cấu hình 44. Kết luận kỹ thuật của V3.6 cho phép thử tiếp, nhưng dự án đã đóng hướng đó theo quyết định của chủ dự án.

[Tiêu chí đã khóa](PROTOCOL.md) · [Giao diện DX-Core](../core/README.md) · [Đối chiếu từng tệp](regression.json) · [Mẫu phi âm thanh](cycle.csv) · [Bảng 576 dòng khớp từng byte](../gate36/scores.csv)

## 1. Phần dùng lại được

Lõi nhận một ngữ cảnh, một giá trị và chi phí mốc. [Phép xếp hạng và phép đảo](../core/include/dx/symbol.hpp), [hai cây dự báo](../core/include/dx/predictor.hpp) và [bộ ước lượng](../core/include/dx/estimator.hpp) chỉ dùng C++17. Khi đưa định dạng khác vào, đầu nối phải tự xây dựng ngữ cảnh có thể phục hồi từ tiền tố đã đọc.

[Đầu nối hồi quy](replay.cpp) giữ bộ tạo đặc trưng trong gate36/context.hpp ở bên ngoài lõi. Trước khi tạo ngữ cảnh, đầu nối che cả giá trị hiện tại và chi phí mốc. Bộ tính mới không đọc bảng điểm chuẩn. [Trình kiểm tra](verify.py) xác thực dấu vết, chạy bộ tính riêng cho từng tệp rồi mới so sánh kết quả. Việc giải nén kho cũ vẫn do trình quan sát V3.6 thực hiện.

## 2. Đối chiếu toàn bộ bộ dữ liệu đã khóa

| Phép kiểm | Kết quả |
|---|---:|
| Khôi phục từng byte bằng cmp và SHA-256 | 18/18 tệp |
| Tổng số byte gốc được kiểm tra | 28.601.795 |
| Byte sai khác | 0 |
| Dấu vết khớp SHA-256 | 18/18 |
| Ký hiệu xử lý qua DX-Core | 24.747.209 |
| Dòng CSV trùng khớp | 576/576 |
| Sai số lớn nhất mỗi ô, mỗi tệp và mỗi nhóm | 0 bit |

| Nhóm | Số ký hiệu | Lợi ích ròng ước lượng V3.6 | Tính lại qua DX-Core |
|---|---:|---:|---:|
| 10 tệp chính | 17.199.330 | 1.399.455,15 bit | 1.399.455,15 bit |
| 8 tệp đối chiếu | 7.547.879 | 716.817,49 bit | 716.817,49 bit |

Kết quả đo cũ được bảo toàn. Không phát sinh thêm mức giảm dung lượng âm thanh. Đây là kiểm thử hồi quy trên dữ liệu cũ. SHA-256 của CSV tạo lại là `99820a2a34e57fdbe64178e481cce33e45e169fa10d9f475b36049e494370b4e`.

## 3. Kiểm tra ngoài âm thanh

Đầu nối thứ hai dự đoán góc tiếp theo bằng góc gần nhất cộng bước thay đổi gần nhất, lấy modulo 256. Cùng một đầu nối xử lý hai chuỗi. Mọi thông tin đều xuất phát từ những giá trị mà bộ đọc đã biết.

| Mẫu 16.384 byte | Ước lượng ròng | Quyết định ban đầu | Gói thử thực | Số byte giữ lại |
|---|---:|---|---:|---:|
| Góc tăng đều từng 3 đơn vị | +130.926,65 bit | Thử nén | 22 | 22 |
| Giả ngẫu nhiên xorshift32 | −131,45 bit | Giữ nguyên | 16.617 | 16.384 |

Hai chế độ trực tuyến và kiểm toán cho cùng kết quả nhân quả. Để kiểm tra quyết định, bộ thử vẫn ghi cả hai gói bằng một dự báo cố định rồi đọc lại từ trạng thái mới. Cả hai gói khôi phục đúng từng byte và cả sáu trường hợp hỏng đều bị từ chối. Với lựa chọn giữ nguyên, tệp gốc nằm ngoài gói. Chưa có chi phí một kho đa định dạng.

Gói thực đã tính 16 byte tiêu đề và phần kết thúc. Phép ước lượng dùng mô hình trộn, còn bộ ghi thử dùng một dự báo logistic trên thứ hạng. Hai số đo chỉ được đối chiếu về dấu của lợi ích. Chuỗi góc hoàn toàn xác định có chủ ý. Không suy rộng tỷ lệ của chuỗi này cho cảm biến thực, JPEG hay video.

## 4. Xác minh độc lập với thư mục dự án

Đã biên dịch riêng thư mục core, chạy bản tối ưu và bản UBSan. Đã lấy lại [cây mã nguồn công khai](https://github.com/nclamvn/dx-audio/commit/b10f2ee2cba3a0744d50b3f734daff5bf596d106) và lặp lại các kiểm thử cùng phép chấm trên 18 dấu vết đã xác thực. Môi trường dùng Linux x86-64 little-endian, GCC 14.2.0, Python 3.12.16 và tắt gộp phép nhân cộng số thực.

- Kiểm tra 8.947.504 trường hợp xếp hạng và đảo, bốn tổng xác suất, 200 tiền tố cập nhật hậu nghiệm cùng quyết định hòa vốn. So sánh với thứ tự sắp xếp độc lập cho mọi bảng từ 2 đến 289 giá trị và kiểm tra thêm sáu kích thước lớn tới 65.536.
- Xác nhận trình đọc từ chối độ dài sai, giá trị, trường, vị trí và chi phí không hợp lệ. Bộ so sánh phát hiện thiếu dòng, đảo dòng, đổi số đếm, số không hữu hạn và sai lệch vượt ngưỡng.
- Kiểm thử đầu tiên từng giả định hai xác suất giữ nguyên trong toàn bộ ký hiệu mở đầu. Mô hình học sau từng bit. Phép kiểm đã được sửa để kiểm tra xác suất 1/2 ngay trước bit đầu và so sánh hai lần khởi tạo độc lập. Không sửa thuật toán hay ngưỡng nghiệm thu.

### Chạy không cần tệp nhạc

Từ gốc kho dùng Bash, GNU Make, C++17, Python 3.11 trở lên và các công cụ GNU thông dụng.

```sh
set -e
sha256sum -c gate40/evidence.sha256
make -C core test
make -C core sanitize
core/build/cycle | cmp - gate40/cycle.csv
make -C gate40
python3 gate40/test_regression.py -v
```

### Tái lập đầy đủ

Dùng bộ CC0 trong [hướng dẫn V3.6](../gate36/README.md), SHA-256 `d6ce8351c4b45d9bed00a9b2141fc9ff321c47a3e70c26770fca634b42b47c80`. Giải nén để có data/primary, data/transfer, data/archives và data/tree.json. Chỉ chạy bộ giải nén nghiên cứu trên nguồn tin cậy đã xác thực. Dùng thư mục tạm mới để trình quan sát thực sự giải nén lại.

```sh
set -e
tmp=$(mktemp -d)
(cd gate36 && sha256sum -c evidence.sha256)
python3 gate36/build.py --portable
python3 gate35/verify.py data --skip-decode
python3 gate36/observe.py data "$tmp/traces" --jobs 2
cmp gate36/observed.json "$tmp/traces/observed.json"
python3 gate40/verify.py "$tmp/traces" "$tmp/result" --jobs 2
cmp gate36/scores.csv "$tmp/result/scores.csv"
cmp gate40/regression.json "$tmp/result/regression.json"
```

Hai lệnh cmp cuối kiểm tra mức khớp tuyệt đối của môi trường đã đo. Với môi trường khác, xem các sai số trong regression.json và ngưỡng đã khóa. Cổng V4.0 chưa nghiệm thu tốc độ, khả năng đọc tệp lạ, tính di động của gói thử hay mức tiết kiệm của bất kỳ định dạng mới nào.
