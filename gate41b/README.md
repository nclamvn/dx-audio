# DXJ V4.1b · Thử nghiệm độc lập trên 1.000 JPEG

**Kết luận ngày 26/12/2026 · Chưa đạt Gate V4.1b.** Bốn trong năm điều kiện đạt. DXJB có dung lượng tổng nhỏ nhất trong bốn công cụ trên mẫu này nhưng lợi thế so với JPEG XL thấp hơn ngưỡng 5%. Giữ nguyên tiêu chí đã khóa và công bố cả kết quả không đạt.

[Đề cương khóa trước](https://github.com/nclamvn/dx-audio/commit/866ee318ab8c959ed210017cc8607e0849a39444) · [Phiên bản được chấm](https://github.com/nclamvn/dx-audio/commit/ab1ef7c116f3d24d540432beb75b92db60e43800) · [Biên bản máy đọc](summary.json) · [Tự chạy lại](REPRODUCE.md) · [Kiểm tra chéo](TESTS.md)

## Năm tiêu chí

| Tiêu chí | Kết quả | Đánh giá |
|---|---|---|
| Thử độc lập ít nhất 1.000 tệp | 500 BSDS500 và 500 ImageNet mẫu | Đạt |
| Đối chiếu Lepton và Brunsli | Cả hai khôi phục đủ 1.000 tệp | Đạt |
| Nhỏ hơn JPEG XL ít nhất 5% | 3,9362% toàn bộ và 3,8849% trên giao chung | Chưa đạt |
| CPU giải nén dưới 5 lần JPEG XL | 3,8223 lần, trung vị ba lượt | Đạt |
| Khôi phục từng byte và bao phủ ít nhất 99% | 1.000/1.000, không tệp chép nguyên | Đạt |

## Tổng byte phải lưu

| Phương pháp | 500 BSDS500 | 500 ImageNet | 1.000 JPEG | Giảm so với gốc |
|---|---:|---:|---:|---:|
| JPEG gốc | 36.991.351 | 56.264.891 | 93.256.242 | |
| [JPEG XL 0.11.2, effort 9](results/jxl.csv) | 30.779.268 | 47.832.657 | 78.611.925 | 15,70% |
| [Dropbox Lepton](results/lepton.csv) | 30.246.045 | 47.200.331 | 77.446.376 | 16,95% |
| [Google Brunsli](results/brunsli.csv) | 29.977.676 | 47.223.258 | 77.200.934 | 17,22% |
| **[DXJB](results/dxj.csv)** | **29.402.440** | **46.115.175** | **75.517.615** | **19,02%** |

[Danh sách đầu vào](results/panel.csv) gồm 1.000 JPEG giữ nguyên như nhận từ các nguồn. Tính theo tổng byte, bao gồm chi phí gói, không lấy trung bình phần trăm từng ảnh. Mọi gói được đọc lại bằng tiến trình riêng, so SHA-256 và cmp. Mỗi phương pháp tính đủ byte gốc khi phải giữ nguyên. Không cộng thêm chi phí quản trị của một kho hỗn hợp giả định.

JPEG XL từ chối hai hồ sơ màu ICC, tổng 327.852 byte, ở các tệp 0611 và 0877. Trên 998 tệp còn lại, JPEG XL cần 78.284.073 byte và DXJB cần 75.242.817 byte. DXJB nhỏ hơn ở 963/998 tệp. Trên 1.000 tệp, DXJB nhỏ hơn Lepton 2,49% và Brunsli 2,18%, lần lượt thắng 978 và 964 tệp.

## Tốc độ

| Tổng giây CPU giải nén trên 998 tệp | Lượt 1 | Lượt 2 | Lượt 3 | Trung vị |
|---|---:|---:|---:|---:|
| DXJB | 164,067 | 161,301 | 163,299 | 163,299 |
| JPEG XL | 42,503 | 42,722 | 42,740 | 42,722 |

[Từng cặp đo](results/paired.csv) dùng một tiến trình C++ cho mỗi lần giải nén một tệp. Hai phương pháp đổi thứ tự theo tệp và lượt. CPU tính cả khởi tạo và I/O, không tính lệnh đối chiếu ngoài. Có tối đa sáu tệp hoạt động đồng thời. Tổng thời gian CPU khác thời gian chờ thực tế. Khi chỉ chạy một tệp một lúc trên mẫu 100 tệp, tỷ lệ là 3,46 lần. Phép thử này đo riêng, không thay tiêu chí chính.

[Thay đổi](LOCK.md) gồm tám đặc trưng, bộ đếm gọn, bảng tra xác suất và phép toán AVX2, mã hóa khoảng theo byte cùng việc chỉ tính dự báo biên sau khi biết hệ số AC khác 0. Vẫn dùng đầu đọc JPEG và phép xếp hạng DC khả nghịch. DXJB có bộ dự báo và luồng mã riêng. Chưa kiểm định khả năng đọc gói qua các kiến trúc CPU khác nhau.

## Vì sao hụt 5%?

Cần giảm thêm ít nhất 836.287 byte trên toàn bộ 1.000 tệp và 872.948 byte trên 998 tệp chung. Hai số này là hai phép kiểm có phần giao, không cộng lại. Ngay cả khi giảm cả 35 gói thua JPEG XL về đúng bằng đối thủ, vẫn còn thiếu 772.557 byte trên tập chung.

| Kích thước JPEG gốc | Tệp chung | DXJB nhỏ hơn JPEG XL |
|---|---:|---:|
| Dưới 50 kB | 162 | 6,31% |
| Từ 50 đến dưới 100 kB | 526 | 4,59% |
| Từ 100 đến dưới 200 kB | 271 | 3,10% |
| Từ 200 kB | 39 | 2,94% |

[Phân tích sau nghiệm thu](diagnosis.json) dùng 1 kB bằng 1.000 byte. Nhóm từ 100 kB trở lên chiếm 90,61% phần thiếu ròng tính theo byte. Đó là quan hệ trên mẫu này, chưa xác lập kích thước là nguyên nhân.

[So sánh cùng 100 ảnh](results/compare.csv) chọn các số 0005, 0015 đến 0995. DXJ V4.1 gốc cần 7.939.949 byte, DXJB cần 7.998.130 byte và JPEG XL cần 8.309.683 byte. Lợi thế giảm từ 4,45% còn 3,75%. Bộ dự báo gọn đổi khoảng 0,70 điểm phần trăm cho tốc độ trên mẫu này. Quay về bộ cũ cũng chưa đủ đạt 5%. Cần khảo sát phân bố hệ số, bảng lượng tử và khoảng sai số dự báo ở các ảnh dung lượng lớn hơn trước khi viết ứng viên tiếp theo.

## Phạm vi

Đây là nghiên cứu tái nén JPEG tuần tự, không có kết luận chung về mọi JPEG hay ưu thế toàn diện so với các bộ nén khác. Chưa sử dụng làm định dạng lưu trữ duy nhất. Không thay thế V4.1 hoặc thay đổi nhánh chính. Tất cả ảnh nằm ngoài Git.

[Kiểm toán](audit.py) · [Chẩn đoán](diagnose.py) · [Mã băm bằng chứng](evidence.sha256)
