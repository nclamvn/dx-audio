# Tái lập DXJ V4.1

Cần Linux x86-64, C++17, GNU Make, cmp, libzstd và OpenSSL kèm tệp tiêu đề. Đã thử với GCC 14.2, Python 3.12, Pillow 13.0.0, libjpeg-turbo 3.2.0, Zstandard 1.5.7, gói Python zstandard 0.25.0 và libjxl 0.11.2. Dùng bản có tệp tiêu đề libjxl-dev để biên dịch đối chứng C++. Dữ liệu đầu vào đều nằm ngoài kho. Chạy tại gốc nhánh research/gate-v4.1.

## Kiểm tra biên bản và thử nhanh

```sh
set -e
sha256sum -c gate40/evidence.sha256 --quiet
sha256sum -c gate41/evidence.sha256 --quiet
python3 gate41/audit.py --check
make -C gate41
make -C gate41 sanitize
python3 gate41/check.py gate41/build/dxj
python3 gate41/check.py gate41/build/ubsan/dxj
```

## Dùng thử trên một JPEG tin cậy

```sh
w=$(mktemp -d)
gate41/build/dxj pack input.jpg "$w/example.dxj"
gate41/build/dxj unpack "$w/example.dxj" "$w/restored.jpg"
cmp input.jpg "$w/restored.jpg"
wc -c input.jpg "$w/example.dxj"
```

Lệnh pack in lần lượt mã chế độ, số byte scan gốc, số byte phần phụ sau nén, số byte dữ liệu hệ số và tổng số byte gói. Chế độ 2 dùng DX-Core có dự báo không gian. Chế độ 1 là đối chứng flat. Chế độ 0 chép dữ liệu gốc vào gói để bảo toàn chuỗi byte. Luôn so chiều dài gói thật trước khi chọn lưu. Chương trình chỉ tạo tệp mới. Giữ lại bản gốc. Đây là công cụ nghiên cứu cho dữ liệu tin cậy và chưa có bảo đảm tương thích lâu dài hay giữa các kiến trúc CPU.

## Tái lập hai nhóm chính và phép khảo sát bổ sung

```sh
set -e
w=$(mktemp -d)
git clone https://github.com/MohamedBakrAli/Kodak-Lossless-True-Color-Image-Suite.git "$w/kodak"
git -C "$w/kodak" checkout --detach dd2e1105fe8d9afe1120cd7e4c0e5e41f509a81b
git clone https://github.com/ianare/exif-samples.git "$w/exif"
git -C "$w/exif" checkout --detach 5332a9cf0220e9c6c93f88a187daa90808051e10
python3 gate41/dataset.py "$w" "$w/panel" > "$w/manifest"
cmp gate41/panel.json "$w/manifest"
make -C gate41
python3 gate41/bench.py "$w/panel" "$w/dx" --jobs 2
cmp gate41/dx.csv "$w/dx/dx.csv"
python3 gate41/baselines.py "$w/panel" "$w/std"
cmp gate41/baselines.csv "$w/std/baselines.csv"
g++ -std=c++17 -Wall -Wextra -Werror -O3 gate41/reference.cpp -o gate41/build/reference -l:libjxl.so.0.11
for i in 1 2 3
do
    python3 gate41/native.py "$w/panel" "$w/dx/dx.csv" "$w/std/baselines.csv" "$w/run$i"
done
python3 gate41/sensitivity.py "$w/kodak" "$w/extra"
cmp gate41/sensitivity.csv "$w/extra/sensitivity.csv"
```

Trên máy thử, thư viện đã có sẵn. Tệp tiêu đề được lấy từ [nguồn libjxl 0.11.2](https://github.com/libjxl/libjxl/tree/332feb17d17311c748445f7ee75c4fb55cc38530/lib/include/jxl), với JXL_EXPORT trống cho ứng dụng Linux và version.h tạo theo phiên bản đó. Không cần bước này nếu đã có bộ tiêu đề hệ thống tương ứng.

Chương trình native kiểm tra mã băm gói với bảng ban đầu và đối chiếu lại từng byte sau khi khôi phục. Chỉ dùng native để so tốc độ giữa hai bộ mã. Các tệp CPU khác do bench và baselines tạo khi đo chức năng dùng ranh giới tính thời gian khác nhau. Tệp native1, native2, native3 là các phép đo đã ghi, không yêu cầu thời gian tái lập trùng khớp.
