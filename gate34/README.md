# DX-Audio V3.4 · Khai thác quan hệ giữa hai kênh

**Gate còn mở.** Trên 10 MP3 mới, giảm 2,0209% từ V2 và lớn hơn V3.3 tổng cộng 2.563 byte. 60/60 kho nén khôi phục đúng từng byte. Tất cả các cặp thời gian CPU đều đạt ngưỡng.

[Biên bản nghiệm thu](RESULTS.md) · [Tiêu chí](PROTOCOL.md) · [Cấu hình](LOCK.md) · [Mẫu](panel.json) · [Từng bài](tracks.csv) · [Tổng hợp](summary.json)

Thử nghiệm nén lại MP3 MPEG-1 Layer III và phục hồi đúng từng byte. V3.4 dùng mô hình thời gian cùng sai số của V3.2 cấu hình 6 làm nền. Bộ dự báo liên kênh thay cho phần hiệu chỉnh bổ sung của V3.3. V3.3 cấu hình 44 vẫn được đo trên cùng tệp để so sánh trực tiếp.

## Kiểm toán không cần nhạc

Chạy từ thư mục gốc nhánh research/gate-v3.4 trên Linux với Python 3.12, trình biên dịch C++17 và tiện ích cmp. Bộ kiểm toán đọc các nhật ký đã lưu, kiểm tra tính nhất quán rồi tính lại quyết định. Mã thoát 0 xác nhận tính nhất quán. Điểm nghiệm thu nằm trong trường status.

```bash
(cd gate34 && sha256sum -c evidence.sha256)
python3 gate34/audit.py
python3 gate34/costs.py
python3 gate34/sensitivity.py
python3 -m unittest discover -s gate34 -v
```

## Dùng với một MP3

Chỉ thử với tệp tin cậy. Lõi kế thừa packMP3 và chưa được thẩm định để xử lý tệp tùy ý từ mạng. Luôn giữ bản gốc. Kiểm tra băm giúp phát hiện sai khác, không xác thực nguồn.

```bash
python3 gate34/build.py --portable
python3 gate34/codec34.py estimate input.mp3
python3 gate34/codec34.py pack input.mp3 song.dx34
python3 gate34/codec34.py unpack song.dx34 restored.mp3
cmp input.mp3 restored.mp3
```

Lệnh pack tự giải mã để kiểm tra một lần trước khi ghi. Lệnh verify nhận lần lượt đường dẫn kho nén và MP3 gốc. Bộ giải mã chỉ cần tệp DX34 cùng phần mềm. Đầu tệp 78 byte gồm bốn byte DX34, phiên bản 1, số cấu hình, tám byte độ dài nguồn, SHA-256 nguồn và SHA-256 của phiên bản kèm cấu hình và nội dung nén. Lệnh estimate không tạo kho nén. Nó duyệt toàn bộ dự báo để tính số byte ước lượng và trần dự trù riêng của cấu hình 11.

## Quan hệ liên kênh

Gọi x là hệ số kênh đã đọc và y là hệ số kênh cần mã hóa, trong miền hệ số lượng tử có dấu đã chặn độ lớn ở 15. Tại vị trí p, chỉ dùng tối đa 12 cặp đã giải mã có chỉ số lớn hơn p trong cùng lượt. Đặt A = Σx², B = Σy² và C = Σxy.

* Khóa tương quan bằng sign(C) × floor(7C²/(AB)) khi AB khác 0, ngược lại bằng 0. Nhân hai kênh với các hệ số dương riêng biệt hoặc hoán vị hai kênh sẽ giữ nguyên khóa. Đảo dấu đúng một kênh sẽ đổi dấu khóa.
* Khóa cân bằng bằng floor(14A/(A+B)) khi tổng dương, ngược lại bằng 7. Khóa giữ nguyên khi cùng nhân hai kênh với một hằng số khác 0. Đổi độ lớn hai kênh độc lập có thể làm khóa thay đổi.
* Ước lượng cục bộ ở dạng Q4 bằng 16x tại p nhân C/A, làm tròn về 0 và chặn ở ±480. Khi A bằng 0, dự báo bằng 0. Đổi dấu kênh đầu giữ nguyên dự báo của kênh sau. Đổi dấu kênh sau đổi dấu dự báo. Hai tính chất này được kiểm tra trực tiếp trên hàm sản xuất.
* Hồi quy bình phương tối thiểu đệ quy ngắn hạn ở kênh thứ hai nhận bốn biến từ kênh đầu cùng sáu biến lịch sử. Các đặc trưng liên tục và khóa rời rạc tham gia bộ trộn xác suất. Mô hình ngắn hạn của kênh thứ hai cùng một nhóm khóa được tách riêng khi khung dùng mid/side. Kênh thứ nhất giữ mô hình nền.

Các tính chất đại số trên áp dụng cho đầu vào của hàm tính khóa. Lượng tử hóa, chặn hệ số, đổi bộ mã và thay đổi toàn bộ luồng đều có thể ảnh hưởng kết quả. Không suy ra rằng dung lượng nén bất biến theo những phép biến đổi này. Không dùng giá trị y hiện tại trước khi đọc nó. Mỗi tệp bắt đầu từ trạng thái rỗng.

| Cấu hình | Dự báo chéo mới | Tách khung mid/side |
|---|---|---|
| 11 | Có | Có |
| 2 | Tắt | Có |
| 9 | Có | Tắt |
| 0 | Tắt | Tắt |

Các cấu hình 0 và 2 vẫn sử dụng thông tin liên kênh vốn có ở V3.2. Cấu hình 0 giữ cùng mô hình nền với V3.2 và sử dụng đầu tệp DX34. Các cấu hình khác chỉ phục vụ khảo sát. Không chọn cấu hình theo tệp.

## Kiểm tra gói dữ liệu

Gói DX-Audio-V3.4-CC0.zip có SHA-256 `9d9d43e25bd531baacfcceee0d55a8c213742152afc5562827778f142aebad28`. Giải nén gói mẫu vào data. Mã nguồn và nhật ký được lưu trong GitHub. Thư mục fresh chứa 10 MP3 nguyên tệp, primary chứa 10 kho DX34 và tree.json là danh mục lấy từ [FreePD](https://github.com/0lhi/FreePD/tree/cf011c7016595833b550a88ff127f089188b25f8). Có thể tự tập hợp MP3 theo các URL và tên id.mp3 trong panel.json. Trình kiểm tra không truy cập mạng. Có thể bỏ tùy chọn --tree nếu chỉ kiểm tra MP3.

```bash
python3 gate34/inputs.py data/fresh --tree data/tree.json
python3 gate34/verify.py data --jobs 2
```

Lệnh đầu dùng FFmpeg và so chữ ký, chế độ khung, nội dung MPEG, nguồn và thứ hạng chọn mẫu. Lệnh sau giải mã lại từng tệp, so trực tiếp với MP3 gốc, gọi cmp và thử chín biến thể dữ liệu hỏng mỗi tệp.

## Đo lại

Bản dựng mặc định nhắm đến CPU x86-64-v4 có AVX-512. Thêm --portable vào lệnh build.py trên máy khác. Không dùng thời gian của hai bản dựng khác nhau để kết luận về tốc độ trên cùng phần cứng. Dùng thư mục runs mới. Thứ tự và số CPU dưới đây phản ánh máy đo. Trên Linux khác, chọn các số hiệu CPU khả dụng tương ứng. Đợt paired cần đúng một lõi cố định cho mỗi tác vụ để kiểm toán.

```bash
bash v2/make.sh
python3 gate34/build.py
python3 gate34/trial.py forecast data/fresh runs --jobs 5 --cpus 7,8,0,1,2
python3 gate34/trial.py paired data/fresh runs --jobs 2 --cpus 7,8
python3 gate34/trial.py controls data/fresh runs --jobs 8
python3 gate34/audit.py --runs runs
```

Trong lúc đo, mỗi tệp chạy hai phiên bản luân phiên thứ tự theo số thứ tự trong panel.json, cùng lõi cho cả nén và giải nén. Thời gian bao gồm xử lý của Python, tạo tiến trình, băm nội bộ và lõi mã hóa. Tách dự báo, biên dịch, đọc ghi bên ngoài và lệnh cmp. Trong [nhật ký gốc](forecast.json), cờ mid/side của lõi cũ chỉ được đặt khi xử lý kênh thứ hai. Vì vậy nhãn lr_0 chứa chi phí chung của kênh đầu ở cả hai chế độ. [Bảng đã chuẩn hóa nhãn](decisions.csv) dùng pooled cho kênh đầu và chỉ tách lr với ms ở kênh sau. Không dùng nhãn lr_0 để suy ra chi phí riêng của các khung trái/phải. Chỉ các quyết định đi qua bộ trộn mới xuất hiện trong bảng này. Các cột dung lượng cuối cùng luôn đo bằng số byte thật. Tốc độ đo lại phụ thuộc máy. Nhánh thử nghiệm không thay đổi V2 hay V3.3.
