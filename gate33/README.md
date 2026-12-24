# DX-Audio V3.3 · Chọn dự báo theo số bit đã tốn

**Gate còn mở.** Mười bản thu mới giảm gộp 1,7989% so với V2. Để đạt 3% còn cần tiết kiệm 118.739 byte. Hai ngưỡng CPU trung vị đều đạt. V3.3 tiết kiệm thêm 5.259 byte so với V3.2 trên chính mười bản thu này.

[Kết quả và giới hạn](RESULTS.md) · [Tiêu chí](PROTOCOL.md) · [Cấu hình](LOCK.md) · [Mẫu](panel.json) · [Bảng từng tệp](tracks.csv) · [Tổng hợp](summary.json) · [Đối chứng stereo](sensitivity.json)

## Kiểm toán số liệu không cần tệp nhạc

Chạy từ thư mục gốc nhánh research/gate-v3.3. Môi trường đã kiểm tra là Linux với Python 3.12, GCC 14.2 và C++17. Trên máy có shasum có thể thay sha256sum bằng shasum -a 256.

```bash
(cd gate33 && sha256sum -c evidence.sha256)
python3 gate33/audit.py
python3 gate33/supplement.py
python3 -m unittest discover -s gate33 -v
```

OPEN là quyết định nghiệm thu được tính lại từ dữ liệu đã lưu. Mã thoát 0 của kiểm toán xác nhận tính nhất quán của số liệu. Việc đối chiếu trực tiếp tệp nhạc cần thêm dữ liệu ở phần dưới.

## Nén, dự báo và kiểm tra một tệp

Chỉ thử với MP3 MPEG-1 Layer III và kho nén có nguồn gốc tin cậy. Giữ tệp gốc. Bản thử dùng lõi packMP3 và chưa qua thẩm định để mở tệp tùy ý. Không dùng giá trị băm thay cho xác thực nguồn.

```bash
python3 gate33/build.py --portable
python3 gate33/codec33.py estimate input.mp3
python3 gate33/codec33.py pack input.mp3 song.dx33
python3 gate33/codec33.py unpack song.dx33 restored.mp3
cmp input.mp3 restored.mp3
```

Có thể chạy lệnh verify với hai đối số song.dx33 và input.mp3. Lệnh pack tự kiểm tra bằng một lượt giải mã. Phép đo CPU tách riêng hai thao tác này. Lệnh estimate là tùy chọn. Nó duyệt toàn bộ mô hình và không viết tệp nén. Trường ceiling_bytes là trần dự trù cho cấu hình này. Chưa có kết luận về giới hạn nén tối ưu của tệp.

Cấu hình 44 là mặc định. Cấu hình 60 ép bật dự báo bổ sung cho ba nhóm có hiệu chỉnh. Phần đầu dài 78 byte lưu chữ ký định dạng DX33, phiên bản 1, mã cấu hình, độ dài nguồn, SHA-256 nguồn và SHA-256 của phiên bản kèm cấu hình và luồng nén. Giải nén chỉ cần đúng bộ đọc và tệp DX33. Mỗi tệp bắt đầu từ trạng thái mô hình ban đầu.

## Kiểm tra gói mẫu

Gói DX-Audio-V3.3-CC0.zip có SHA-256 `485393353a2c45ea4cd7a7b7bd6507c0181ec4281bfc5251809200f9ac2c1454`. Gói gồm source, fresh và primary. Thư mục source có 10 bản nguồn được ghi công trong CREDITS.csv. Thư mục fresh có đủ 28 MP3. Thư mục primary có 10 tệp DX33 tính điểm. Kho Git lưu mã nguồn và số liệu. Tên nguồn, đường dẫn và dấu vân tay nằm trong [panel.json](panel.json).

Sau khi dựng bộ đọc và giải nén gói mẫu vào thư mục data, kiểm tra 28 đầu vào rồi giải mã và so từng byte 10 tệp DX33.

```bash
python3 gate33/verify.py data/fresh --primary data/primary --jobs 2
```

Muốn tạo lại đầu vào, chạy lệnh dưới trong môi trường FFmpeg 7.1.6-0+deb13u1 có libmp3lame và libshine. Thư mục đích phải chưa tồn tại. Nếu bản FFmpeg khác tạo ra MP3 khác chữ ký, dùng trực tiếp data/fresh để tái lập phép đo.

```bash
python3 gate33/prepare.py data/source rebuilt
```

## Chạy lại từ đầu

Máy đo dùng x86-64-v4 với AVX-512. Bản dựng mặc định bên dưới nhắm đến kiến trúc này. Trên máy khác thêm --portable vào lệnh build.py và ghi rõ khác biệt khi so thời gian. Đã xác nhận bản dựng portable trên Linux x86-64 đọc đủ 10 tệp mẫu. Chưa kiểm tra Apple Silicon. Dùng thư mục kết quả mới cho mỗi đợt.

```bash
bash v2/make.sh
python3 gate33/build.py
python3 gate33/trial.py forecast data/fresh runs
python3 gate33/trial.py paired data/fresh runs
python3 gate33/trial.py controls data/fresh runs
python3 gate33/baseline.py data/fresh runs
python3 gate33/verify.py data/fresh --runs runs
```

Công cụ verify.py đối chiếu 112 kho nén trên đĩa với chữ ký đã công bố, đối chiếu bảng chi phí, dự báo và kết quả V2 gắn bộ đếm. Nó sử dụng nhật ký cũ cho phần phát triển nằm ngoài điểm chính. Tệp trong runs ghi thời gian mới, có thể khác lần đo ban đầu. Mặc định chạy tối đa tám tác vụ đồng thời. Có thể thêm --jobs 1 cho từng lệnh trial.py và baseline.py trên máy nhỏ.

Hai phép thử riêng dưới đây có thể thực hiện độc lập. Phép thử stereo chỉ dùng gói hiện tại. Phần phát triển dùng lại năm tệp nhỏ nhất từ [tập V3.1](../gate31/holdout.json), lưu dưới tên id.mp3 trong old_inputs. Chúng nằm ngoài gói mẫu mới.

```bash
python3 gate33/stereo.py data/source data/fresh lr_run
python3 gate33/trial.py dev old_inputs devrun
python3 gate33/audit.py --replay runs devrun
```

Bảng stereo dành cho đợt đã công bố nằm trong stereo.json. Để tính lại bảng từ một đợt mới, dùng hàm compute trong supplement.py với nội dung lr_run/stereo.json, các quan sát cùng đợt và panel.json. Thời gian không tham gia điểm của thí nghiệm phụ.
