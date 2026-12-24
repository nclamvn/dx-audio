# DX-Audio V3.1b · Chẩn đoán khả năng nén

[Xem kết luận và tiêu chí](RESULTS.md) · [Giao thức](PROTOCOL.md) · [Kiểm tra bổ sung](REPLICATION.md) · [Số liệu 14 bài](tracks.csv) · [Số liệu trên bài mới](validation.csv)

Thư mục này chứa bộ đo và một bộ mã thử nghiệm. Tệp đích vẫn là chính MP3 đầu vào, gồm cả thẻ và dữ liệu phụ. Chỉ dùng tệp tin cậy. Giữ bản gốc. Bản dựng đã kiểm tra trên Linux x86-64, GCC 14.2 với Python 3.12. RLS dùng số thực double, chưa kiểm tra khả năng giải mã chéo kiến trúc.

## Kiểm toán hồ sơ đã công bố

Từ thư mục gốc, không cần tệp nhạc. Lệnh report tính lại các chỉ số từ dữ liệu ghi nhận. Mã thoát 0 xác nhận hồ sơ nhất quán. Xem primary_status và supplement_status để biết quyết định cho từng tập.

```bash
python3 gate31b/report.py
python3 -m unittest discover -s gate31b
```

## Thử cấu trúc vị trí cuối vùng trên MP3 cục bộ

```bash
python3 gate31b/build.py
python3 gate31b/codec.py pack input.mp3 song.dx3b
python3 gate31b/codec.py unpack song.dx3b restored.mp3
python3 gate31b/codec.py verify song.dx3b input.mp3
cmp input.mp3 restored.mp3
```

Đầu tệp DX3B dài 78 byte. Gồm chữ ký bốn byte, cấu hình V3.1 một byte, mã thí nghiệm một byte có dấu, kích thước gốc tám byte theo thứ tự big-endian và hai mã SHA-256. Mã đầu kiểm tra MP3, mã sau kiểm tra hai byte cấu hình nối với luồng bên trong có chữ ký DZ. Cấu hình +3 dùng khoảng cách cuối vùng, −3 chỉ hiệu chỉnh xác suất và 9 tắt tám đầu vào quá khứ. DX31 đối chiếu dài 77 byte phần đầu. Không chọn định dạng ngắn nhất theo từng tệp. Bộ giải mã cập nhật từ các ký hiệu trước đó. Không gửi thêm trọng số theo tệp.

## Tái lập toàn bộ

Chuẩn bị MP3 theo id trong [14 bài gốc](../gate31/holdout.json) tại inputs và [tập A](panelA.json), [tập B](panelB.json) tại new. Lệnh đọc tệp cục bộ, không tải nhạc. Cần trình biên dịch C++17, Python 3, cmp và Bash. Mỗi lần đo dùng thư mục mới. Cấu hình jobs thay đổi thời gian chạy, không đổi mô hình.

```bash
set -e
python3 gate31b/build.py
python3 gate31b/base.py
python3 gate31b/experiment.py ledger inputs trial --jobs 4
python3 gate31b/experiment.py mask inputs trial --jobs 4
python3 gate31b/source.py inputs trial
python3 gate31b/select_feature.py trial
python3 gate31b/experiment.py check inputs trial --jobs 4
python3 gate31b/experiment.py remainder inputs trial --jobs 4
python3 gate31b/experiment.py new new trial --panel A --jobs 4
python3 gate31b/experiment.py new new trial --panel B --jobs 4
python3 gate31b/report.py trial regenerated
cmp gate31b/summary.json regenerated/summary.json
cmp gate31b/evidence.json regenerated/evidence.json
cmp gate31b/windows.csv regenerated/windows.csv
```

## Phương pháp và cách đọc

- Mỗi lần chạy đặt lại trạng thái. Các hàm ghi bit gắn chi phí cho nhóm đang xuất bit, kể cả bit hoãn. Tổng vật lý chính xác. Phân bổ tại biên nhóm và cửa sổ gần đúng theo quy ước ghi bit. Cột header tính từ phần còn lại sau mọi lần ghi số học, kiểm tra với kích thước đầu tệp hợp lệ. Các cột phân rã theo điểm phần trăm lấy mẫu số V2, riêng cột có vs_raw dùng MP3. Phần khác chứa cả chi phí đầu tệp. Đếm bit nguồn trực tiếp từ quá trình đọc Huffman, kể cả khi phải lùi lại nhóm cuối.
- Điểm dấu xét mọi hệ số khác 0. Dự báo RLS dài đúng tính 1, sai tính 0, giá trị dự báo bằng 0 tính 0,5. Độ lớn dùng giá trị lượng tử chặn ở 15, chưa gồm phần mở rộng. relative_error là tổng độ lệch tuyệt đối giữa dự báo và hệ số có dấu, chia tổng độ lớn, chỉ trên vị trí khác 0. Đây là chỉ số chẩn đoán tính trong quá trình đọc toàn bộ dữ liệu, chưa phải dự báo nhanh cho tệp chưa đọc.
- Thống kê trong bài dùng cửa sổ 40 khung, 160 khối kênh trên mẫu stereo. Chỉ dùng cửa sổ đủ 160 khối, ít nhất 100 dấu và mẫu số dương. Tính tương quan hạng Spearman giữa điểm dấu và mức tiết kiệm bit phổ từ V2 trong từng bài. Dịch vòng dãy mức tiết kiệm nửa bài làm kiểm tra độ nhạy bổ sung. Các cửa sổ lân cận phụ thuộc nhau. Không coi chúng là những bài độc lập.
- Phép can thiệp giữ nguyên hai hệ số kế cận của khối đang giải mã. Đặt tám phần tử lịch sử trong vector đầu vào mười chiều về 0 trước khi dự báo và cập nhật. NLMS dùng tám phần tử đầu trong đó có sáu đầu vào quá khứ. Cả hai RLS dùng đủ mười phần tử. V2 và các ngữ cảnh khác vẫn có lịch sử. Vì vậy chi phí đo được là ảnh hưởng của nhóm đầu vào bị tắt trong cấu hình này.
- Bản thử hiệu chỉnh xác suất trên các sự kiện nhị phân của V3.1 đã có. Mỗi ô giữ tổng sai số y−p và tổng p(1−p), lấy hệ số bằng tổng sai số chia cho 32 cộng tổng phương sai, chặn tại ±15/16. Cộng tích của hệ số và p(1−p) vào p. Tính bằng số nguyên, chia đôi trạng thái khi tổng phương sai đạt 4096. Cập nhật sau khi dự báo, không nhìn ký hiệu tương lai. Đối chứng B phân nhóm theo loại sự kiện và 16 khoảng xác suất. P, R, E thêm khóa vào ô. Mỗi phép thử giữ nguyên các sự kiện khác.
- P đảo hướng dấu theo hệ số khác 0 gần nhất trong ba hệ số trước. Nếu cả ba bằng 0 thì không có mốc và giữ hướng gốc. R lấy tỷ lệ độ lớn trên bốn giá trị thuộc hai khối. E dùng khoảng cách tới cuối vùng count1, mẫu khác 0 của các hệ số đứng trước theo thứ tự giải mã trong nhóm cuối và các dải khoảng cách rộng ở xa hơn. Tính bất biến chỉ áp dụng cho khóa, không áp dụng cho toàn tệp. Mã kiểm tra ở invariants.cpp.
- Mức lợi lý tưởng là tổng log₂ của xác suất ký hiệu sau hiệu chỉnh chia xác suất cũ. So từng khóa với đối chứng trên cùng loại sự kiện. Tệp choice.json ghi các phép tính theo bit. Chỉ E được triển khai thành luồng xác nhận. Sau khi đo bốn bài trọng tâm, đo thêm mười bài cũ để biết tổng kích thước thực. Kết quả trên cả 14 bài chỉ dành cho phát triển.
- Trong lượt đo ban đầu, dùng cấu hình không bật đặc trưng mới của V3.1 để mô phỏng V2 cho kết quả sai mã kiểm tra ở Item Shop. Đã thay bằng bộ trộn nguyên bản V2 và đo lại đủ 14 tệp. Tất cả trùng bản lưu. Không sử dụng phép đo sai. Mã nguồn V2 và V3.1 không bị sửa.
