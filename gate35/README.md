# DX-Audio · Gate V3.5

**Kết luận ngày 25/12/2026**. Giữ V3.3 cấu hình 44. Kết quả tiền kiểm là `STOP_FAMILY`. Ước lượng ròng tốt nhất đạt 61.260 bit trên ngưỡng 1.032.944 bit. Chưa triển khai bộ nén V3.5.

[Biên bản nghiệm thu](RESULTS.md) · [Tiêu chí](PROTOCOL.md) · [Phép đo đã khóa](LOCK.md) · [Điều chỉnh trình đọc](ERRATA.md) · [Kết quả tổng hợp](summary.json) · [72 dòng số liệu](scores.csv)

## Kiểm tra nhanh tại thư mục gốc

Dùng Linux little-endian, Python từ 3.11, trình biên dịch C++17, cmp và sha256sum. Đã thử bằng Python 3.12 và GCC 14.2. Phần phân tích chỉ dùng thư viện chuẩn. Chỉ chạy bộ giải mã nghiên cứu với các đầu vào tin cậy đã kiểm tra. Mã giữ giấy phép của kho gốc.

```sh
(cd gate35 && sha256sum -c evidence.sha256)
python3 gate35/audit.py
mkdir -p gate35/build
c++ -std=c++17 -O3 -ffp-contract=off gate35/score.cpp -o gate35/build/score
c++ -std=c++17 -O2 -ffp-contract=off gate35/properties.cpp -o gate35/build/properties
gate35/build/properties
python3 gate35/test_gate35.py
```

Lệnh kiểm toán tính lại kết luận từ số liệu lưu sẵn. Kết quả âm của giả thuyết vẫn là một lần chạy thành công. Năm bài kiểm thử bao gồm kiểm tra dữ liệu sai, ngưỡng số nguyên, giới hạn 578 vị trí, độ nhạy theo từng bài và đối chiếu xác suất tuần tự.

## Tái lập từ từng byte

Giải nén DX-Audio-V3.5-CC0.zip vào data tại gốc kho. Tệp ZIP có 49.686.658 byte và SHA-256 `d6ce8351c4b45d9bed00a9b2141fc9ff321c47a3e70c26770fca634b42b47c80`. Trong đó có 18 MP3, 18 kho DX33, danh sách nguồn, giấy phép CC0, cây Git nguồn và hướng dẫn. Kho Git chỉ lưu mã và kết quả. Xem [danh sách chính](../gate34/panel.json) và [danh sách kiểm tra chéo](transfer.json). Có thể dùng các MP3 cùng SHA-256 theo tên id.mp3 trong primary và transfer để tạo lại kho DX33 bằng cách bỏ qua lệnh sao chép tệp dx33. Khi thiếu kho gốc, bỏ qua bước verify cho tới khi có đủ tệp tham chiếu.

Tiếp tục sau các lệnh kiểm tra nhanh. Cần khoảng 1,2 GB cho dữ liệu trung gian, nên dùng thư mục làm việc trống. Có thể giảm --jobs xuống 1.

```sh
python3 gate35/build.py --portable
python3 gate35/verify.py data --jobs 2
mkdir work35
cp data/archives/*.dx33 work35/
python3 gate35/observe.py data/primary data/transfer work35 --jobs 2
python3 gate35/run.py work35 work35/results.csv --jobs 2
python3 gate35/audit.py --observed work35/observed.json --scores work35/results.csv --traces work35
python3 gate35/replay.py work35 --jobs 2 > work35/replay.csv
```

- verify.py kiểm tra thứ hạng, mã băm Git của MP3, SHA-256 của MP3 và kho nén, chín phép làm hỏng mỗi kho và giải nén bằng V3.3 nguyên bản. So sánh trực tiếp qua cmp.
- observe.py tạo một tệp trace cho mỗi bản thu từ bản sao V3.3 có gắn công cụ đo. Có thể chỉ định --archives với thư mục chứa các tệp id.V33.bin của V3.4 cho 10 bài chính. Nếu cần chạy lại từ đầu, dùng thư mục mới. Tệp trace chứa dữ liệu có thể phục hồi một phần tín hiệu nên không đưa lên Git.
- run.py chạy riêng từng tệp. Chốt độ dài trên nhóm chính trước khi chấm nhóm kiểm tra chéo. audit.py xác minh số lượng, băm, đối chiếu mốc, chi phí, thứ tự các cận và kết luận.
- replay.py thay phép gộp theo cả tệp bằng cập nhật hậu nghiệm sau từng cụm 32 hệ số. Dùng lại phần đọc và tính xác suất từng mô hình. Chương trình dừng nếu sai lệch đạt 0,001 bit trên bất kỳ tệp nào.
- Số liệu gốc nằm trong [observed.json](observed.json), [replay.csv](replay.csv) và [verification.txt](verification.txt). Các giá trị chi tiết được lưu ở độ chính xác đầy đủ trước khi làm tròn trong báo cáo.
