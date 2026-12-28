# DXW5 V6.3

Bản nghiên cứu nén trọng số BF16 và suy luận trên CPU x86-64. Gói mã kèm kết quả thăm dò, phép đo ngắn và các đối chứng. Báo cáo HTML và dữ liệu tám cặp dài được đính kèm trong bản công bố. Tệp kết quả đi kèm cho phép tính lại thống kê trên máy không có AVX-512. Gói không phân phối trọng số của các nhà phát hành.

## Những gì đã thay đổi

- Trước khi ghi tệp, bộ chuyển đổi lấy mã R54 đã kiểm tra từ kho DX62. Mỗi 256 trọng số có một vùng 320 byte. Bốn cặp mặt nạ chiếm 64 byte đầu, tiếp theo là bốn dải 64 byte chứa dấu và phần phân số sau phép dịch. Vùng chính trong từng ma trận bắt đầu tại biên 64 byte. Mặt nạ biểu diễn ba hạng số mũ phổ biến nhất và đường thoát cho các hạng còn lại.
- Mỗi ma trận có một vùng riêng cho độ dịch, bảng tra và chuỗi ngoại lệ. Các mức của chuỗi chỉ làm tròn đến byte. Bộ đọc loại phần thừa của từ 64 bit cuối mỗi mức. Bộ kiểm chứng đảo hoán vị và dựng lại bố cục cũ bằng một đường độc lập để đối chiếu.
- Bộ nạp dùng mmap chỉ đọc. Sau kiểm tra SHA-256 cho từng ma trận, CPU truy cập trực tiếp dữ liệu nén. Với một token, hàm nhân khôi phục mẫu bit BF16 trong thanh ghi rồi thực hiện tích vô hướng AVX-512 BF16. Nhiều token đầu vào dùng bộ đệm từng khối, tối đa 65.536 trọng số. Vùng chỉ mục, bộ đệm tạm và KV cache vẫn dùng RAM.
- Khi mở mô hình, bộ chọn nhóm ma trận theo chiều rộng, sự có mặt của hiệu chỉnh cột và tỷ lệ trọng số thoát khỏi ba hạng đầu. Nó thử bốn khoảng đọc đón trước trên các khối mẫu. Quy tắc và ngưỡng nằm trong src/bridge.cpp. Chưa có bộ giải toàn cục chọn phép biến đổi tối ưu từ mọi biểu diễn khả nghịch.
- Đây là bộ chạy cho Qwen2.5-3B-Instruct, một chuỗi, chọn token có điểm cao nhất. Tệp DX63 dùng riêng với bộ chạy này. Hỗ trợ lớp thử ở mô hình khác không có nghĩa là bộ chạy có thể sinh văn bản trên mọi kiến trúc. Không mở tệp hoặc chỉ mục không đáng tin. Mã nghiên cứu không phải trình đọc tệp đã được kiểm định an toàn cho dịch vụ công cộng.

## Kiểm tra số đã công bố

Từ thư mục dxw, dùng Python 3.11 trở lên với lệnh python, Bash và sha256sum trên Linux. Giữ bản gốc để đối chiếu. Script kiểm tra dấu băm rồi tính lại bảng từ dấu vết thô, không dùng mạng. Python 3.12 là phiên bản đã dùng khi đo.

```bash
bash work.sh check
```

Bên trong archives/DXW5-V6.3-Validation.zip, thư mục results chứa JSON theo lượt, gồm thời gian, mã token và SHA-256 của toàn bộ 151.936 logit FP32 từng bước. CSV tên mô hình chứa phép đo bảy phép nhân ma trận với vector giả lập. Thư mục stats có bảng tổng hợp. Thư mục logs ghi chi tiết thứ tự chạy. Lượt ngắn và lượt dài là các tập riêng. Bằng chứng có dấu băm là phép đối chiếu với dữ liệu đã chốt. Người kiểm chứng độc lập nên biên dịch và chạy lại.

## Dựng lại từ đầu trên cloud

Dùng máy Linux x86-64 có AVX-512 BF16, VBMI, VBMI2, BW và BMI2, GCC hỗ trợ C++17, OpenMP, libssl-dev, libzstd-dev, zstd, GNU coreutils, curl, unzip, tar, taskset, Python và pip. Các lệnh benchmark giả định CPU logic 1 đến 8 dùng được. Cần Internet để tải mã llama.cpp và các tệp mô hình đã chốt phiên bản. Nên dành tối thiểu 16 GiB RAM và 35 GiB đĩa trống cho quy trình 3B. Thời gian toàn bộ có thể kéo dài nhiều giờ. Không chạy tác vụ nặng đồng thời.

```bash
bash work.sh setup
bash work.sh chat "Vì sao có thể viết cùng một số bằng nhiều phân số khác nhau?" --tokens 128
bash work.sh bench
bash work.sh full
bash work.sh layers
bash work.sh analyze
```

- setup giải nén bộ dựng V6.2 đi kèm, lấy trọng số đúng revision, tạo đối chứng GGUF và tệp work/build/weights.dx63. Các tệp nguồn tải về trong vùng làm việc mới của bộ dựng cũ được dọn sau khi xác nhận khôi phục. Tệp mô hình không bị đẩy lên máy chủ bên ngoài.
- chat hỗ trợ thêm --jsonl. Mỗi dòng đầu vào là một đối tượng JSON có trường prompt và trường tokens tùy chọn. Đầu vào tối đa 512 token và tổng ngữ cảnh tối đa 4.096 token. Mỗi câu hỏi bắt đầu với KV cache trống.
- bench chạy một cặp dài, 30 cặp ngắn, bốn cặp khởi động lạnh và bốn nhóm có thêm hai đối chứng nội bộ. full chạy riêng 30 cặp dài. Lệnh có thể tiếp tục các lượt đã hoàn tất khi giữ nguyên tệp thực thi. Muốn đo mới hoàn toàn, giải nén lại vào thư mục khác.
- layers lấy các phần trọng số xác định trước và đo bảy ma trận của mỗi lớp. Phần tải ngoài họ Qwen dùng đúng revision trong src/ood.py. Mỗi ảnh chụp dữ liệu đều có dấu băm để so sánh.
- analyze ghi kết quả mới vào work/stats. Kiểm tra nhật ký nếu quy trình dừng. Kiểm thử thiết bị khác đòi hỏi xem lại ghim CPU và bộ lệnh hỗ trợ.
- Có thể dùng bash work.sh proof để kiểm lại 434 tensor và mọi khối. Để xuất hai tệp safetensors, tạo trước một thư mục trống rồi dùng bash work.sh restore /absolute/empty/folder. Mã mở tệp đích ở chế độ chỉ tạo mới.
- Lệnh bash work.sh audit q7 q8 q14 đọc tuần tự khoảng 61 GB dữ liệu từ ba bộ trọng số đã chốt. Có thể thực hiện từng mô hình riêng. Tệp tạm là các bảng kiểm tra. Không cần lưu toàn bộ trọng số. Mỗi ma trận được mã hóa, khôi phục và kiểm byte. Ma trận có khối không nén được có đường dự phòng R54. Bảng này chỉ tính payload từng tensor và loại trừ tokenizer, căn chỉnh và chỉ mục. Phép đo tốc độ sinh văn bản cần bộ nhớ lớn hơn và bộ chạy tương thích với từng mô hình.

## Đọc các đối chứng

S là thư viện CPU và llama.cpp gốc được giữ lại trước khi vá. A là V6.2 dựng cùng trình điều khiển và số luồng. F là BF16 dùng cách chia việc của DX. D là V6.3. Phần xử lý token đầu vào của S vẫn đi qua llama.cpp gốc. Tất cả dùng cùng bộ trọng số, câu hỏi, KV FP32 và chiều dài thử. Tốc độ gộp bằng tổng số bước chia tổng số giây giải mã, không tính phần đọc đầu vào. Chỉ số wall_gain còn tính kênh giao tiếp với tiến trình và kiểm tra băm sau mỗi bước. Dữ liệu first_s có ý nghĩa với nhóm cold vì nhóm khác có chạy làm nóng. Bộ nhớ cực đại lấy từ VmHWM. Không gọi tỷ lệ giảm dung lượng tệp là tỷ lệ giảm RAM.

Trong thử nghiệm ấn định chiều dài, chương trình vẫn chọn token sau dấu kết thúc. Xem kết quả đến dấu kết thúc đầu tiên khi đánh giá một câu trả lời thông thường. Bảng phân đoạn chỉ dùng để xem xu hướng theo độ dài. Đơn vị lấy mẫu để tính bootstrap là cặp tiến trình, không phải từng token hay đoạn 256 bước. Khi các câu hỏi lặp lại hoặc máy chủ có nhiễu theo thời gian, khoảng ước lượng chưa thể đại diện cho mọi tải công việc.

## Nguồn mã và dữ liệu

Điểm xuất phát là gói DXW5 V6.2. Tệp LICENSE-llama.cpp kèm trong gói dựng. Các mã phiên bản của trọng số và mã kiểm tra nằm trong stats và bộ dựng. Tất cả trọng số thuộc điều kiện phân phối của nhà phát hành. Không có bản quyền hay giấy phép mới được áp đặt lên mã của tác giả.
