# Tái lập Gate V4.1b

## Kiểm toán nhanh

Từ gốc nhánh research/gate-v4.1b với Python 3.12 và GNU coreutils, không cần ảnh.

```sh
set -e
sha256sum --quiet -c gate41/evidence.sha256
sha256sum --quiet -c gate41b/evidence.sha256
python3 gate41b/audit.py --check
```

Lệnh cuối xác minh số liệu khớp với biên bản. Kết quả thành công của lệnh chỉ nói rằng kiểm toán khớp. Hãy đọc trường verdict để biết kết quả cổng.

## Dùng thử một ảnh tin cậy

Cần Linux x86-64-v3 có AVX2, GCC 14.2, GNU Make, thư viện phát triển Zstandard và OpenSSL. Mỗi tệp mới phải có đường dẫn chưa tồn tại. Luôn giữ ảnh gốc. Định dạng thử nghiệm DXJB khác DXJ1 ở V4.1.

```sh
set -e
make -C gate41b
w=$(mktemp -d)
gate41b/build/dxj pack input.jpg "$w/test.dxj"
gate41b/build/dxj unpack "$w/test.dxj" "$w/restored.jpg"
cmp input.jpg "$w/restored.jpg"
wc -c input.jpg "$w/test.dxj"
```

Trường đầu trên stdout của pack là chế độ ghi. Giá trị 2 dùng mô hình hệ số. Giá trị 0 lưu nguyên tệp kèm phí để bảo toàn dữ liệu ngoài phạm vi. So sánh kích thước gói đầy đủ với ảnh gốc trước khi chọn lưu. Chưa có cam kết đọc được lâu dài hoặc trên kiến trúc khác.

## Nguồn và phiên bản

- [BSDS500](https://github.com/BIDS/BSDS500/tree/a04b7c6c3a9f0ace74bf205c72a43d32e1c72722/BSDS500/data/images) và [ImageNet samples](https://github.com/EliSchwartz/imagenet-sample-images/tree/bc69043e2862758a1906c6a24a792bb28c6bb2ff). Kho thử chỉ lưu tên tương đối và mã băm. Xem điều kiện của chủ sở hữu trước khi sử dụng hoặc phân phối ảnh.
- [Lepton](https://github.com/dropbox/lepton/tree/f34c7f42d2e0d688239cb880648dc152713c4eae) của Dropbox đã ngừng hỗ trợ. Chỉ dùng bản này trong môi trường thử nghiệm cô lập cho các mẫu tin cậy. [Brunsli](https://github.com/google/brunsli/tree/c18b9625ef045b0b89ebb4439ae2339e2160df71) của Google. Mã nguồn đối chứng giữ nguyên. Xây dựng từ tệp nguồn bằng GCC, thư viện hệ thống Brotli và zlib, tạo tệp tiêu đề phiên bản và macro xuất ký hiệu trong thư mục xây dựng.
- JPEG XL dùng libjxl 0.11.2 với bộ tiêu đề tương ứng, cùng chương trình [reference.cpp](../gate41/reference.cpp) với V4.1. Nếu thiếu bộ tiêu đề đóng gói thì xem [ghi chú dựng V4.1](../gate41/REPRODUCE.md). Dùng Python 3.12, Pillow 13.0.0 và libjpeg-turbo 3.2.0 cho kiểm tra đầu vào. Dùng zstd 1.5.7 để nén phần phụ.
- Tái tạo 39 tệp V4.1 theo hướng dẫn V4.1 và đặt DEV trỏ tới thư mục đó. Chỉ dùng các tệp cũ để so trùng và phát triển. Chúng không tham gia 1.000 kết quả.

## Tái lập đủ 1.000 tệp

Thực hiện tại gốc kho bằng Bash. Thư mục công cụ bên ngoài tách biệt dữ liệu và kết quả.

```sh
set -e
repo=$PWD
w=$(mktemp -d)
mkdir -p "$w/bin" "$w/refs"
git clone https://github.com/BIDS/BSDS500.git "$w/bsds"
git -C "$w/bsds" checkout --detach a04b7c6c3a9f0ace74bf205c72a43d32e1c72722
git clone https://github.com/EliSchwartz/imagenet-sample-images.git "$w/inet"
git -C "$w/inet" checkout --detach bc69043e2862758a1906c6a24a792bb28c6bb2ff
python3 gate41b/panel.py "$w" "$DEV" "$w/data"
cmp gate41b/results/panel.csv "$w/data/panel.csv"
git clone https://github.com/dropbox/lepton.git "$w/refs/lepton"
git -C "$w/refs/lepton" checkout --detach f34c7f42d2e0d688239cb880648dc152713c4eae
git clone https://github.com/google/brunsli.git "$w/refs/brunsli"
git -C "$w/refs/brunsli" checkout --detach c18b9625ef045b0b89ebb4439ae2339e2160df71
(cd "$w/refs" && bash "$repo/gate41b/build_refs.sh" brunsli && bash "$repo/gate41b/build_refs.sh" lepton)
cp "$w/refs/bin/"* "$w/bin/"
g++ -std=c++17 -O3 gate41/reference.cpp -o "$w/bin/jxl" -l:libjxl.so.0.11
make -C gate41
make -C gate41b
make -C gate41b sanitize
python3 gate41/check.py gate41b/build/dxj
python3 gate41/check.py gate41b/build/ubsan/dxj
cp gate41b/build/dxj "$w/bin/dxj"
for method in jxl lepton brunsli
do
    python3 gate41b/bench.py "$w" "$method" --jobs 2
done
python3 gate41b/bench.py "$w" dxj --jobs 6
python3 gate41b/bench.py "$w" paired --jobs 6
python3 gate41b/compare.py "$w" "$repo" "$w/comparison"
```

Lepton dùng một luồng, cấu hình lưu gói đơn của bản Dropbox. Dựng với commit rút gọn bảy ký tự như lần chạy ở đây nếu muốn so khớp phiên bản. Thời gian CPU phụ thuộc môi trường. Đo theo từng tiến trình một luồng bằng getrusage. Ở lượt chính đã giới hạn CPU khả dụng cho các tác vụ paired và dxj vào 2 đến 7 của máy dùng thử, mỗi lượt chạy tối đa sáu tệp song song. Thời gian của hai bước nén và giải nén ban đầu ở bảng riêng còn phụ thuộc số tiến trình chạy cùng lúc. Chỉ dùng paired.csv để quyết định chỉ tiêu tốc độ.

Muốn kiểm toán lần chạy mới, tạo một bản sao thư mục gate41b, đặt panel.csv vào results, sao chép từng results.csv từ thư mục phương pháp thành results/tên-phương-pháp.csv và chạy audit.py không kèm --check. Không ghi đè bằng chứng đã khóa.

Đo thêm một tiến trình trên đúng 100 tệp được chọn ở trên và kiểm tra chẩn đoán đã lưu bằng các lệnh sau. Lần chạy trong báo cáo giới hạn serial.py vào CPU 7.

```sh
python3 gate41b/serial.py "$w"
python3 gate41b/diagnose.py | cmp - gate41b/diagnosis.json
```

Lệnh kiểm tra thứ hai sử dụng các bảng đã lưu trong kho. Muốn tính từ dữ liệu chạy lại thì đưa thêm comparison/compare.csv và serial/serial.csv vào thư mục results của bản sao rồi chạy diagnose.py của bản sao.
