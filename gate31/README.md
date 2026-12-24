# DX-Audio V3.1

Thử nghiệm nén lại MP3 MPEG-1 Layer III có thể khôi phục từng byte. Tệp DX31 cần bộ giải mã riêng. Trạng thái nghiệm thu và số liệu trong [báo cáo](RESULTS.md), [CSV](results.csv) và [giao thức](PROTOCOL.md). Các thư mục V1 và V2 được giữ nguyên.

## Chạy tại máy

Yêu cầu Python 3.9 trở lên, Bash, trình biên dịch C++17 và cmp. Đã thử nghiệm trên Linux x86-64, GCC 14.2, Python 3.12. Chỉ dùng tệp MP3 và tệp nén tin cậy. Giữ bản gốc để đối chiếu. Chạy từ thư mục gốc của kho mã.

```bash
python3 gate31/build.py
python3 gate31/codec31.py estimate input.mp3 --bytes 3500000
python3 gate31/codec31.py pack input.mp3 song.dx31
python3 gate31/codec31.py unpack song.dx31 restored.mp3
python3 gate31/codec31.py verify song.dx31 input.mp3
cmp input.mp3 restored.mp3
```

Lệnh estimate chỉ dự toán dung lượng. predicted_bytes là giá trị dự báo và ceiling_bytes là cận trên dự toán cho triển khai này. Nếu cận trên lớn hơn ngân sách, công cụ chưa thể xác nhận đạt. Chế độ này tính xác suất của toàn bộ ký hiệu và có thể mất thời gian tương đương nén thật. Chế độ lấy mẫu nhanh của V3.0 vẫn dự báo cho V2, chưa hiệu chỉnh cho DX31.

Lệnh pack tự giải nén đối chiếu trước khi ghi. Đích phải là đường dẫn mới. Mặc định dùng CTD, có thể thêm --profile C, --profile T hoặc --profile D để thử riêng từng phương án. Tệp nén lưu mã cấu hình để giải mã tự động. Bộ mã này đang nghiên cứu. Tính tương thích dài hạn và liên kiến trúc chưa được xác lập.

## Mô hình

Bản dựng riêng kiểm tra V2.sha256 và tạo mã dẫn xuất trong thư mục build. Mô hình xác suất V2 vốn đã dùng thông tin liên kênh, lịch sử và tần suất. Ba thử nghiệm đo phần tăng thêm trên nền đó.

- C học quan hệ có dấu giữa kênh thứ hai và kênh đầu, kết hợp các hệ số lân cận trong kênh hiện tại. Trọng số cập nhật theo sai số bình phương trung bình chuẩn hóa (NLMS). Mức khớp và sai lệch cục bộ được tính sau khi hiệu chỉnh hệ số khuếch đại.
- T giữ lịch sử bốn khối cùng loại cho mỗi kênh. Một bộ NLMS và hai bộ bình phương tối thiểu đệ quy (RLS) ước lượng từng vị trí phổ từ khối trước và các vị trí vừa giải mã. Hai hệ số quên là 61/64 và 13/16. Trọng số được đặt lại sau 96 và 36 quan sát để tránh sai số tích lũy. Mô hình mới lấy dấu, độ lớn, độ tin cậy và mức đồng thuận làm ngữ cảnh. Bộ lọc tuyến tính đổi dấu dự đoán khi đảo toàn bộ cực tính. Chưa chứng minh độ dài tệp bất biến với mọi phép biến đổi tín hiệu.
- D phân nhóm theo mật độ, độ lớn trung bình, tỷ lệ đỉnh trên tổng và mẫu dấu trong vùng đã đọc. D cũng giảm một nửa bước cập nhật trọng số dự báo dấu. Kết quả D là hiệu quả của nhóm thay đổi này.
- CTD kết hợp cả ba trong cùng bộ trộn xác suất. Không lưu mô hình huấn luyện riêng cho từng bản. Mỗi tiến trình bắt đầu từ trạng thái mới. Không có bước chọn kết quả nhỏ nhất sau khi nén.

Trong hai lượt thử phát triển ban đầu, một tệp có nhóm bốn hệ số cuối kéo dài đến vị trí 577 làm lộ lỗi giới hạn mảng. Trước khi chốt mã, đã mở rộng vùng lưu trữ và vùng đệm cho ngữ cảnh lân cận của DX31, kiểm tra lại bằng bản dựng có kiểm tra chỉ số và đối chiếu tệp gốc. V2 đóng băng không được sửa trong thử nghiệm này.

## Định dạng và dự toán

Đầu tệp ngoài gồm 77 byte theo thứ tự big-endian. Bốn byte DX31, một byte chọn cấu hình (1, 2, 4 hoặc 7), tám byte độ dài MP3, 32 byte SHA-256 của MP3 và 32 byte SHA-256 của byte cấu hình nối với luồng bên trong. Luồng này có chữ ký DZ. Mã kiểm tra giúp phát hiện sai khác dữ liệu. Tệp không chứa bản MP3 dự phòng. RLS dùng binary64, tắt gộp phép nhân cộng khi biên dịch. Chưa thử giải cùng luồng trên ARM.

Chế độ dự toán bỏ qua ghi đầu tệp, cập nhật khoảng mã số học và ghi bit. Gọi H là số byte đầu tệp và dữ liệu khởi đầu, I là tổng chi phí ký hiệu tính theo bit và E là phần bù làm tròn của bộ mã 31 bit theo [phân tích V3.0](../gate3/README.md). Điểm dự đoán được làm tròn từ H + (I + 0,2 E)/8. Cận trên dự toán được làm tròn lên từ H + (I + E + 10)/8. Chỉ số 0,2 là hệ số kinh nghiệm cũ. Cận trên dùng số thực dấu phẩy động và chưa được kiểm chứng hình thức cho mọi đầu vào.

## Nghiệm thu và tái lập

Không cần nhạc để kiểm toán các bản ghi đã công bố. Lệnh report trả mã 1 khi không qua ngưỡng. Các kiểm thử hồi quy kiểm tra cả trường hợp không đạt.

```bash
python3 gate31/report.py
python3 -m unittest discover -s gate31
```

Để tái lập từ dữ liệu gốc, đặt các tệp MP3 đúng SHA-256 ở inputs theo tên id.mp3 trong [danh mục CC0](holdout.json). Mỗi lần chạy dùng thư mục kết quả mới. Dự báo diễn ra sau ba thử nghiệm riêng và trước khi nén cấu hình kết hợp.

```bash
set -e
bash v2/make.sh
python3 gate31/build.py
mkdir trial31
python3 gate31/compare_pack.py inputs trial31
for mode in V2 C T D preflight CTD
do
    python3 gate31/run.py inputs trial31 "$mode" --jobs 4
done
python3 gate31/report.py --trial trial31
```

Bản đo gốc dùng tối đa tám tiến trình cho mỗi lượt, riêng packMP3 chạy tuần tự. Máy chia sẻ chạy cả các tác vụ khác. Thời gian ghi theo đồng hồ thực tính cả khởi động tiến trình và truyền dữ liệu, không bao gồm biên dịch và cmp. Chỉ dùng để ước lượng chi phí. Báo cáo tái lập so sánh kích thước và mã kiểm tra, không yêu cầu thời gian trùng nhau. Toàn bộ mã dẫn xuất tuân theo giấy phép ở gốc kho. Không phân phối bản ghi âm trong kho mã.
