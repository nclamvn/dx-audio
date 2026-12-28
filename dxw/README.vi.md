# DXW 6.3 · Nén nguyên vẹn trọng số BF16 trên CPU

[English](README.md) · [Phương pháp](METHOD.md) · [Hướng dẫn chạy](docs/runner.vi.md) · [Số liệu từng cặp](benchmark/extended.csv) · [Lịch sử dự án](HISTORY.md) · [47 nhóm đo trên Hugging Face](https://huggingface.co/datasets/nclam/DXW-6.3-CPU-Benchmark)

Nếu mỗi lần sinh một token phải đọc hàng tỷ trọng số, liệu có thể đọc ít byte hơn mà vẫn kịp khôi phục từng trọng số để tính toán?

DXW thử trả lời câu hỏi ấy trên Qwen2.5-3B-Instruct. Ta xem mỗi trọng số như một dãy 16 bit, dịch dãy bit theo hàng và ở một số ma trận còn dịch theo cột. Sau phép dịch, một số mẫu bit xuất hiện thường xuyên hơn. Ta dành mã ngắn cho những trường hợp ấy và giữ đủ thông tin để đảo ngược từng bước. Khi sinh token, CPU khôi phục từng nhóm trọng số ngay trong thanh ghi rồi nhân với vector đầu vào.

| Kết quả trên một máy Xeon Platinum 8573C | BF16 gốc | DXW 6.3 | Thay đổi |
|---|---:|---:|---:|
| Bit trên mỗi trọng số | 16 | 10,580679 | −33,87% |
| Trung bình RAM đỉnh từng tiến trình | 6,06 GiB | 4,12 GiB | −32,03% |
| 8 cặp × 2.048 bước | 5,70 token/s | 6,51 token/s | +14,27% |
| Tính đến lần kết thúc đầu tiên | 5,86 token/s | 6,83 token/s | +16,67% |
| 30 cặp riêng × 16 bước | 6,57 token/s | 8,34 token/s | +26,95% |

**Kết quả tạm thời.** Phép đo dài bị ngắt ở cặp thứ chín trong 30 cặp dự kiến. DX nhanh hơn ở 7/8 cặp hoàn chỉnh và đạt mục tiêu tăng ít nhất 25% ở 2/8 cặp. Khoảng ước lượng bootstrap ghép cặp 95% từ +5,02% đến +24,23%. Ba câu hỏi được dùng lặp lại trên một máy dùng chung. Khi cố định 2.048 bước, chương trình tiếp tục chạy sau tín hiệu kết thúc câu trả lời.

Hai tệp safetensors được dựng lại khớp SHA-256 với bản gốc, kể cả tiêu đề. Trong 16.392 lần so sánh đầu ra, mã token và dấu băm toàn bộ vector điểm số đều khớp. Kích thước DX tính cả tệp, bao gồm chỉ mục, cấu hình và bộ tách token. Mốc 16 bit chỉ tính trọng số BF16.

Với cùng lịch chia việc, mức tăng so với BF16 ở bốn nhóm đối chứng ngắn là 14,06%. So với DXW 6.2, mức tăng 1,86% chưa đủ để kết luận bản mới nhanh hơn ổn định. Các mô hình khác, gồm 7B, 8B và 14B, chỉ được đo bảy ma trận của một lớp. TinyLlama chậm đi 15,73% ở phép đo này.

## Kiểm tra trên máy cá nhân

Dùng Python 3.12. Sau khi tải kho mã, có thể kiểm lại số liệu mà không cần tải mô hình.

```bash
git clone https://github.com/nclamvn/dx-audio.git
cd dx-audio/dxw
python3 -B verify.py
```

[Tải báo cáo HTML](DXW5-V6.3.html) rồi mở trên máy để xem từng lượt. Muốn tự kiểm lại trọng số và đo tốc độ mới, xem [quy trình dựng trên Linux](REPRODUCE.md). Bản này không kèm trọng số, nhạc hoặc ảnh gốc.

Chúng tôi mời người đọc kiểm tra [mã giải nén](src/kernel.hpp), [thiết kế phép thử](src/protocol.json) và [dữ liệu thô](archives/DXW5-V6.3-Validation.zip). Xin gửi cả kết quả thuận lợi và bất lợi khi [phản biện](https://github.com/nclamvn/dx-audio/issues).
