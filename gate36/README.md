# DX-Audio · Gate V3.6

Nghiệm thu khả năng nén thêm của 32 trường nằm ngoài phần hệ số đã chấm ở Gate V3.5. Mốc giữ nguyên là V3.3 cấu hình 44. Bộ đo chỉ thu thập xác suất và tính chi phí. Nó không tạo ra kho nén V3.6.

[Biên bản bằng tiếng Việt](RESULTS.md) · [Tiêu chí](PROTOCOL.md) · [Khóa mô hình](LOCK.md) · [Số liệu gốc](observed.json) · [576 dòng kết quả](scores.csv) · [Tổng hợp](summary.json)

## Kiểm toán từ kết quả lưu sẵn

Chạy tại gốc kho trên Linux little-endian, Python 3.11 trở lên, C++17 và cmp. Đã thử bằng Python 3.12 và GCC 14.2. Chỉ dùng dữ liệu tin cậy. Kiểm tra mã băm trước khi chạy bộ giải nén nghiên cứu.

```sh
(cd gate36 && sha256sum -c evidence.sha256)
mkdir -p gate36/build
c++ -std=c++17 -O3 -ffp-contract=off gate36/score.cpp -o gate36/build/score
c++ -std=c++17 -O2 -ffp-contract=off gate36/checks.cpp -o gate36/build/checks
python3 gate36/audit.py
python3 gate36/test_gate36.py
python3 gate36/dashboard.py DX-Audio-Gate-V3.6.html
```

## Tái lập bằng dữ liệu đầy đủ

Dùng lại bộ DX-Audio-V3.5-CC0.zip có 49.686.658 byte với SHA-256 `d6ce8351c4b45d9bed00a9b2141fc9ff321c47a3e70c26770fca634b42b47c80`. Giải nén vào data để có primary, transfer, archives và tree.json. Các tệp đầu vào, nguồn và giấy phép được liệt kê trong [nhóm chính](../gate34/panel.json) và [nhóm đối chiếu](../gate35/transfer.json). Không đưa MP3 hoặc dấu vết nhị phân lên Git. Cần khoảng 800 MB cho dấu vết.

Dùng tiếp hai tệp thực thi score và checks đã dựng ở trên. Dùng thư mục đầu ra mới cho mỗi lần chạy.

```sh
set -e
mkdir work36
python3 gate36/build.py --portable
python3 gate35/verify.py data --skip-decode
python3 gate36/reproduce.py data --jobs 2 > work36/reproduction.txt
python3 gate36/observe.py data work36 --jobs 2
python3 gate36/run.py work36 work36/scores.csv --jobs 2
python3 gate36/replay.py work36 work36/replay.csv --jobs 2
python3 gate36/precision.py work36 work36/alphabets.json
cmp gate36/alphabets.json work36/alphabets.json
python3 gate36/audit.py --results work36 --traces work36
```

- [reproduce.py](reproduce.py) dùng bộ nén V3.3 nguyên bản, xác minh bằng SHA-256, đối chiếu trong bộ nhớ và cmp với kho tham chiếu. [reproduction.txt](reproduction.txt) ghi lượt dựng portable.
- [build.py](build.py) kiểm tra tệp bằng chứng của V3.3 rồi chèn công cụ quan sát vào bản sao bộ giải nén. [observe.py](observe.py) xác minh tiêu đề, tải trọng và dữ liệu khôi phục. Dòng core trong mỗi tệp chỉ phục vụ đối soát.
- [context.hpp](context.hpp) tạo đặc trưng từ lịch sử và các trường đã biết. [model.hpp](model.hpp) tính xác suất của bốn mô hình, gộp với mốc V3.3 và tính cận. [run.py](run.py) xác minh toàn bộ dấu vết trước khi chấm.
- [replay.py](replay.py) và [replay.cpp](replay.cpp) dùng lại đặc trưng, che giá trị đích cùng chi phí tham chiếu khi dự báo và tính lại hậu nghiệm sau từng ký hiệu. [replay.csv](replay.csv) ghi sai lệch lớn nhất và tổng sai lệch tuyệt đối của mỗi tệp. Đây là kiểm tra phép gộp bằng đường tính thứ hai, có dùng chung phần tạo đặc trưng.
- [precision.py](precision.py) kiểm tra độ nhạy do lượng tử hóa ở tổng tần số 65.536. [alphabets.json](alphabets.json) chỉ lưu số lần xuất hiện của từng cỡ bảng ký hiệu. Phép thử bổ sung này không thay đổi tiêu chí đã khóa.
- [audit.py](audit.py) đối soát lại chi phí theo từng tệp với [V3.5](../gate35/observed.json) và tính lại kết luận. Kết quả ADVANCE_TO_CODEC_TRIAL cho phép đề xuất thử bộ nén thực ở bước sau. Chưa có phép đo tốc độ V3.6.
