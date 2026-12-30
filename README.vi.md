# DX-Audio

**Cùng dự án** · [DXW 6.3 · Nén nguyên vẹn trọng số BF16 trên CPU](dxw/README.vi.md) · [Phương pháp](dxw/METHOD.md) · [Dữ liệu và mã kiểm chứng](dxw/REPRODUCE.md) · [47 nhóm đo trên Hugging Face](https://huggingface.co/datasets/nclam/DXW-6.3-CPU-Benchmark)

DX-Audio nén lại tệp MP3 và phục hồi nguyên vẹn từng byte, bao gồm thẻ thông tin và ảnh bìa nếu có. Dự án phát triển từ [packMP3 1.0g](https://github.com/packjpg/packMP3/tree/e61c11941552f4ffe6e219a847f441d9520d2e50/source) của Matthias Stirner. Bộ giải chỉ khôi phục những gì đã có trong tệp MP3 đầu vào.

## Kết quả trên 10 bản CC0

| Phương pháp | Dung lượng (byte) | Giảm theo tổng số byte | Trung bình từng bài |
|---|---:|---:|---:|
| MP3 gốc | 25.337.423 | | |
| packMP3 | 19.419.009 | 23,36% | 20,91% |
| V1 | 18.788.409 | 25,85% | 23,64% |
| V2 | 18.552.563 | 26,78% | 25,14% |

Cả 30 phép giải đều khớp từng byte. V2 tạo tệp nhỏ nhất trên cả 10 bản nhưng cần nhiều thời gian tính toán hơn. Chỉ *Go Lucky* đạt mức giảm từ 35% với 36,45%. Mục tiêu giảm 35–40% trên tổng dung lượng chưa đạt.

Mười bản này được tách khỏi tập phát triển. Đây là kiểm tra nội bộ trên mẫu nhỏ thiên về nhạc trò chơi. Riêng *Glowsphere* chiếm 43,4% dung lượng gốc. Xem [bảng kết quả](benchmark/results.csv) và [nguồn dữ liệu](benchmark/tracks.json).

## Chạy thử trên Linux

Cần Python 3, Bash, trình biên dịch hỗ trợ GNU++11 và lệnh `cmp`. Chạy từ thư mục gốc. Sử dụng dữ liệu tin cậy và giữ tệp gốc. Các tệp đích phải chưa tồn tại. Giải nén trước khi nghe MP3.

```bash
bash v2/make.sh
python3 v2/codec.py pack input.mp3 archive.dxv2
python3 v2/codec.py unpack archive.dxv2 restored.mp3
python3 v2/codec.py verify archive.dxv2 input.mp3
cmp input.mp3 restored.mp3
```

Với V1, thay lệnh biên dịch bằng `bash v1/make.sh` và dùng `python3 v1/dx.py`. Mỗi phiên bản có bộ giải riêng.

**Khi cập nhật V2**, hãy chạy lại `bash v2/make.sh` vì chương trình sẽ dùng lại tệp thực thi cũ nếu có. [Bản sửa lỗi #1](METHOD.md#v2-compatibility) giữ nguyên các luồng DXV2 đã công bố. Giữ tệp nén cũ và kiểm tra bản giải nén trước khi thay thế bất kỳ tệp nào.

## Tái lập phép đo

Hai lệnh đầu kiểm tra mã nguồn và số liệu lưu sẵn. Lệnh cuối biên dịch cả ba bộ nén rồi đo lại từ các tệp MP3. Lưu từng tệp CC0 theo đường dẫn trong danh mục với tên `inputs/<id>.mp3`. Giữ nguyên cả nội dung lẫn metadata.

```bash
python3 -m unittest discover -s tests -v
python3 benchmark.py
python3 benchmark.py --inputs inputs
```

Xem [phương pháp](METHOD.md) và [giấy phép LGPL-3.0-or-later](LICENSE). Kho mã không chứa bản thu âm.
