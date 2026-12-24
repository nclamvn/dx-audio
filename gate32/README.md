# DX-Audio V3.2 · Sai số dự báo trong nén MP3

**Gate mở.** Trên 10 MP3 mới, giảm 2,5200% so với tổng dung lượng V2. Còn thiếu 87.583 byte để đạt 3%. Tỷ số thời gian CPU trung vị nằm trong giới hạn cho cả hai chiều. Nhánh thử nghiệm, giữ nguyên V2.

[Kết quả](RESULTS.md) · [Tiêu chí](PROTOCOL.md) · [Cấu hình đã khóa](LOCK.md) · [Mẫu](holdout.json) · [Từng bài](tracks.csv) · [Tổng hợp](summary.json)

## Kiểm toán không cần nhạc

Từ thư mục gốc của nhánh research/gate-v3.2, dùng Python 3.12 và trình biên dịch C++17.

```bash
(cd gate32 && sha256sum -c evidence.sha256)
python3 gate32/audit.py
python3 -m unittest discover -s gate32 -v
```

Chạy kiểm toán thành công nghĩa là bảng và quyết định khớp dữ liệu. Chữ OPEN cho biết còn tiêu chí chưa đạt. File paired.json ghi thời gian, số byte và SHA-256 cho V2 và DX32. File reference.json ghi V3.1b E. File ablation.json ghi đối chứng 38. Mỗi tệp nhạc chạy trong tiến trình riêng, không chia sẻ trạng thái học. Kho mã chỉ lưu số liệu và đường dẫn nguồn.

## Dùng thử với dữ liệu tin cậy

Chỉ dùng với MP3 MPEG-1 Layer III và tệp nén do mình tạo. Giữ bản gốc. Các bản thử có mã gốc packMP3, chưa được đánh giá để xử lý dữ liệu tùy ý từ mạng. Không dùng mã kiểm tra thay cho xác thực nguồn.

```bash
python3 gate32/build.py --portable
python3 gate32/codec32.py estimate input.mp3
python3 gate32/codec32.py pack input.mp3 song.dx32
python3 gate32/codec32.py unpack song.dx32 restored.mp3
cmp input.mp3 restored.mp3
```

DX32 lưu phiên bản 1, số cấu hình, độ dài, SHA-256 của bản gốc và SHA-256 của phiên bản kèm cấu hình và nội dung nén. Đầu tệp ngoài dài 78 byte. Lệnh pack có một lượt giải mã tự kiểm sau nén. Khi đo thời gian, trial.py tách hai thao tác ra và tính chi phí kiểm tra nội bộ tương ứng. Lệnh estimate chạy tùy chọn, không cần cho thao tác pack. Bộ giải mã không cần tệp nguồn hay mô hình đã học riêng. Mỗi khi đổi cấu hình phải dùng đúng bộ đọc. Hãy chạy lệnh dựng tường minh trước khi dùng bản mặc định trên máy không có AVX-512.

## Tái lập trên tệp thật

Tạo hai thư mục cục bộ. Trong fresh đặt đúng 10 tệp theo holdout.json, mỗi tệp có tên id.mp3. Trong dev đặt 5 tệp nhỏ nhất ở ../gate31/holdout.json. Dùng đường dẫn tuyệt đối hoặc đường dẫn từ thư mục gốc. Các liên kết trong danh mục chỉ xác định nguồn. Trình thử không tự tải nhạc. Báo cáo gốc dùng Debian Linux x86-64, AMD EPYC 9V74, GCC 14.2, Python 3.12, tối đa tám công việc song song. Dùng build.py không có tham số cho cấu hình x86-64-v4 đã đo. So sánh tốc độ với V2 nguyên bản bao gồm cả khác biệt tối ưu khi biên dịch. Dùng --portable cho máy thiếu tập lệnh tương ứng và đo lại tốc độ riêng.

```bash
bash v2/make.sh
python3 gate32/build.py
python3 gate32/trial.py forecast fresh runs
python3 gate32/trial.py paired fresh runs
python3 gate32/trial.py reference fresh runs
python3 gate32/trial.py ablation fresh runs
python3 gate32/development.py dev runs/development.json
python3 gate32/trace.py fresh runs
python3 gate32/compare.py runs
```

Dùng thư mục runs mới cho mỗi lượt tái lập. Trình so sánh bỏ qua thời gian khi kiểm tra tính khớp của luồng, sau đó chấm lại ngân sách thời gian trên máy đang chạy. Dữ liệu development.json gốc được tạo từ các luồng sàng lọc đã lưu, đóng đầu tệp và giải mã lại bằng bản cuối. Tái lập bằng lệnh development.py sẽ mã hóa và giải mã lại từ đầu. Tệp trace.json đến từ phép kiểm tra bổ sung sau khi đã khóa, không tham gia chọn cấu hình hay đo tốc độ.

## Mô hình

- V3.1b E là CTD với hiệu chỉnh xác suất theo vị trí cuối vùng count1. Với mỗi hệ số phổ lượng tử có dấu y, lấy độ lớn đã chặn ở 15 trước phần mở rộng. Tính sai số e = 16y − h với h là dự báo RLS dài hạn theo đơn vị 1/16. Khi chưa giải mã xong hệ số, chỉ dùng thông tin đã có ở cả hai đầu.
- Tại từng kênh, loại khối và vị trí phổ, học phần hiệu chỉnh bằng NLMS tám đầu vào. Gồm hai sai số trước trên cùng vị trí, sai số của hai vị trí lân cận đã đi qua, hai độ lệch giữa các bộ dự báo, h và hệ số trước tại cùng vị trí. Ngưỡng chặn phần hiệu chỉnh là ±192 đơn vị 1/16. Với tốc độ học nhanh dùng 768 và trung bình mũ 1/4. Với tốc độ chậm dùng 128 và 1/32. Cấu hình 3 chọn theo sai số tuyệt đối làm trơn của từng bộ. Cấu hình 6 dùng nhánh chậm.
- Với hai đại lượng a và b, khóa tỷ lệ lấy phần nguyên của n|a|/(|a|+|b|), quy ước 0 khi cả hai cùng 0. Khóa hướng có ba trạng thái là thiếu mốc, cùng dấu và ngược dấu. Hai khóa bất biến với phép nhân đồng thời bởi cùng số nguyên khác 0 trong miền biểu diễn. Nghịch dấu cả chuỗi làm phần hiệu chỉnh đổi dấu và giữ trọng số học. Lượng tử hóa, chặn và hằng số chống chia cho 0 khiến toàn bộ bộ mã không bất biến theo biên độ.
- Cấu hình 6 phối hợp khóa rời rạc và đầu vào liên tục cho xác suất dấu cùng ngưỡng độ lớn. Cấu hình 38 giữ cùng học sai số và số vị trí trong bộ trộn nhưng thay các khóa chuẩn hóa bằng các nhóm độ lớn thô và dùng mẫu số cố định. Chênh lệch đo hiệu quả của nhóm thay đổi, chưa tách được riêng tác dụng của mỗi khóa. Cấu hình 0 là bản tham chiếu cho các luồng phát triển. 1, 2, 3 lần lượt là nhanh, chậm và chọn theo lịch sử. 22 là bản cắt ngữ cảnh để giảm thời gian. Các nhánh 5, 7, 10, 14 chỉ dành cho thử nghiệm.
- Tối ưu bằng lưu giá trị log-odds cùng bộ đếm, tách vòng cập nhật ngẫu nhiên khỏi phép toán liên tiếp, bố trí lại ma trận RLS và đệm vector bằng số 0. Trình dựng tạo bản sao riêng, kiểm tra nguồn V2 và V3.1 trước khi áp dụng thay đổi. RLS vẫn dùng double với tắt kết hợp phép nhân cộng. Kiểm tra hai cách biên dịch trên cùng CPU không chứng minh khả năng giải mã chéo kiến trúc.
