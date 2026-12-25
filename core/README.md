# DX-Core 4.0

Lõi C++17 để thử xem việc mô hình hóa một chuỗi ký hiệu có đáng chi phí hay không. Chỉ cần thư mục `include/dx` và thư viện chuẩn. Mỗi tệp, mỗi lần giải mã và mỗi phép đo độc lập bắt đầu bằng một đối tượng mới.

## Hợp đồng với đầu nối dữ liệu

1. Đầu nối xác định bảng ký hiệu, giá trị tham chiếu và 32 khóa đặc trưng từ dữ liệu mà phía giải mã đã biết. Không đưa giá trị hiện tại hay chi phí của nó vào khóa.
2. Lõi xếp hạng theo khoảng cách với tham chiếu. Hai giá trị cách đều nhau thì giá trị nhỏ hơn đứng trước. Hàm đảo không cần bảng tra.
3. Ở từng nhánh của cây, `Predictor::walk` đưa ra hai xác suất bit 1 và điểm chia. Hàm gọi lại trả về bit đã biết ở bên ghi hoặc bit vừa giải mã ở bên đọc. Sau đó lõi mới cập nhật. Trong thứ tự khoảng cách, điểm chia dùng đơn vị thứ hạng.
4. Bộ ước lượng `Estimator` chạy hai thứ tự tự nhiên và khoảng cách. Mỗi thứ tự có hai dự báo. Bốn dự báo này cùng mốc gốc tạo 31 cách phối hợp. Đầu nối cập nhật lịch sử sau khi lõi đã nhận ký hiệu.
5. Trừ mọi chi phí bổ sung bằng `screen`. Kết quả dương cho phép thử ghi. Quyết định lưu cuối cùng phải dựa trên độ dài toàn tệp thực sau khi đã kiểm tra phục hồi.

```cpp
#include <dx/estimator.hpp>

dx::Decision estimate(const std::vector<unsigned char>& bytes) {
    dx::Estimator model;
    dx::Key last = 0;
    for (auto v : bytes) {
        dx::Context ctx{1, 256, 0, last, 0};
        ctx.keys[1] = last;
        model.observe(ctx, {v, 8.0});
        last = v;
    }
    auto totals = model.results();
    return dx::screen(totals[1].causal, 128.0);
}
```

Ví dụ dùng mốc đều 8 bit và giả định phí 128 bit. Mỗi ứng dụng cần tự khai báo chi phí phù hợp. Định danh trường, kênh và điều kiện dùng số nguyên không dấu 32 bit. Bảng ký hiệu có từ 2 đến 65.536 giá trị liên tiếp tính từ 0. Chi phí mốc phải hữu hạn, từ 0 đến dưới 512 bit. Khi so với một bộ mã xác suất, đầu nối chịu trách nhiệm cấp chi phí của phân phối mốc hợp lệ.

## Cách đọc kết quả

- `bits` là chi phí mốc. `causal` là lợi ích trước phí của phép trộn có trọng số hậu nghiệm, tính theo bit. Với mỗi nhóm, lấy log cơ số 2 của trung bình 31 tỷ số hợp lý tích lũy. Phép thử độc lập so với cập nhật hậu nghiệm tuần tự tại 200 độ dài tiền tố.
- `grid` dùng lựa chọn tốt nhất sau khi xem hết mỗi nhóm. `retrospective` là cận của bài toán tối ưu trọng số cố định trong họ dự báo đang xét. Cả hai chỉ phục vụ phân tích.
- `Mode::online` mặc định giữ trạng thái dự báo và tổng theo nhóm. Dung lượng tăng theo số trường và nhóm khác nhau. `Mode::audit` còn lưu năm số thực cho mỗi ký hiệu để tính cận. Bảng bộ đếm và trọng số của hai cây chiếm xấp xỉ 36 MiB trước lịch sử của đầu nối.
- Dùng dữ liệu tin cậy và hạn chế số trường do ứng dụng cấp. Sau lỗi khi đang đọc, hủy phiên trước khi thử lại. Phép tính dùng số thực, cần kiểm tra đồng nhất giữa các nền tảng trước khi định nghĩa định dạng lưu trữ lâu dài.

## Tự kiểm tra khi chỉ có thư mục core

```sh
make test
make sanitize
```

[Kiểm tra toán học](tests/check.cpp) · [Đầu nối góc mô phỏng](tests/cycle.cpp) · [Bộ ghi và đọc số học dùng trong kiểm thử](tests/reference.hpp)

Bộ ghi thử dùng riêng dự báo logistic trên thứ hạng, xác suất được lượng tử hóa với mẫu số 65.536. Gói thử có tiêu đề 16 byte gồm mã nhận dạng, số ký hiệu và hai CRC32. Phần tải đã tính cả kết thúc luồng và bốn byte đọc trước. Bộ đọc chỉ nhận gói thử. Nếu gói dài hơn tệp gốc, thí nghiệm giữ nguyên tệp bên ngoài gói. Chưa hỗ trợ định dạng lưu trữ chung, đầu vào không tin cậy hay tương thích đa nền tảng.
