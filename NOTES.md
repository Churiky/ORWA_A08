# Ghi chú kỹ thuật, Giả định và Giới hạn -- ORWA A08

## 1. Giả định đã áp dụng

1. **Bài 1 (`orders.csv`):**
   - Tệp CSV dùng encoding UTF-8, dấu phân tách `,`, dòng 1 là header `order_id,customer_id,status,amount,currency`.
   - `order_id` được đánh dấu đã xuất hiện ngay từ lần đầu gặp trong file, kể cả khi dòng đầu tiên đó bị loại vì lý do khác (ví dụ: `O012` ở dòng 3 bị loại với `MISSING_AMOUNT`, nên lần gặp lại `O012` ở dòng 8 bị loại với `DUPLICATE`).
   - Doanh thu chỉ tính cho đơn `COMPLETED`, `amount` là số nguyên không âm (bao gồm `0`), tiền tệ `VND` hoặc `USD` (`1 USD = 24,800 VND`).
2. **Bài 2 & 3 (`v1.py`, `v2.py`):**
   - Dùng số học nguyên (`// 100`) cho chiết khấu `11%` để làm tròn xuống chính xác và tránh sai số dấu phẩy động.
   - Kiểm tra kiểu bằng `type(value) is int` để từ chối `True`/`False` (vì `bool` là lớp con của `int` trong Python).
   - Các trường dư trong từng object đầu vào được bỏ qua, giữ nguyên `id` và thứ tự phần tử.

## 2. Những điểm đề không quy định rõ & Cách xử lý thận trọng

1. **Phần tử thiếu `id`, `id` không phải chuỗi, `id` rỗng hoặc phần tử không phải JSON object (Bài 2 & 3):**
   - Đề yêu cầu giữ `id` trong kết quả nhưng không định nghĩa mã lỗi khác ngoài `INVALID_INPUT`.
   - Cách xử lý: Nếu phần tử không phải `dict`, trả `{"id": None, "error": "INVALID_INPUT"}`; nếu thiếu `id` hoặc `id` không phải `str` hoặc `id == ""`, trả `{"id": item.get("id"), "error": "INVALID_INPUT"}` mà không tự sinh `id` giả hoặc mã lỗi mới.
   - **Lưu ý giả định triển khai:** Đề bài chỉ nêu `id` là *"chuỗi duy nhất"*, không quy định rõ có chấp nhận chuỗi rỗng (`""`) hay không. Việc `v1.py` và `v2.py` từ chối `id == ""` là validation bổ sung ở tầng triển khai để phòng ngừa dữ liệu bất thường (không phải quy tắc bắt buộc từ đề), và không ảnh hưởng tới `sample_v1.json` hay `sample_v2.json`.
2. **JSON hỏng hoặc root không phải JSON array:**
   - Đề chỉ mô tả giao diện mảng JSON. Ở tầng CLI, `v1.py` và `v2.py` thông báo lỗi ra `stderr` và trả exit code `1` để tránh nhầm lẫn với lỗi nghiệp vụ `INVALID_INPUT` của từng đơn.
3. **Giá trị `amount` sai định dạng (không phải số nguyên) hoặc thiếu `order_id`/`customer_id` trong CSV (Bài 1):**
   - Đề chỉ quy định 5 mã lý do (`DUPLICATE`, `STATUS`, `MISSING_AMOUNT`, `NEGATIVE_AMOUNT`, `CURRENCY`).
   - `process_orders.py` không tự bịa mã lý do thứ 6; nếu gặp trường hợp này sẽ ném `UnexpectedDataError` nêu rõ số dòng và giá trị gốc. Trên dữ liệu thực tế `orders.csv`, không có dòng nào rơi vào trường hợp này.

## 3. Kiểm tra bất thường dữ liệu thực tế

- Đã kiểm tra toàn bộ 50 dòng dữ liệu trong `orders.csv`:
  - Toàn bộ dòng đều có đủ `order_id`, `customer_id`, `status`, `currency` và đúng 5 cột.
  - Có 2 dòng thiếu `amount` (`O012` ở dòng 3 và dòng 8; dòng 3 bị loại `MISSING_AMOUNT`, dòng 8 bị loại `DUPLICATE`).
  - Có 1 dòng `amount = -100` (`O018` dòng 20 -> `NEGATIVE_AMOUNT`).
  - Có 1 dòng `currency = EUR` (`O024` dòng 16 -> `CURRENCY`).
  - Có 2 dòng `amount = 0` (`O030` dòng 36 hợp lệ với doanh thu `0`, dòng 48 bị `DUPLICATE`).
  - Có 2 dòng `USD` (`O006` dòng 46 hợp lệ `28 USD = 694,400 VND`, dòng 50 bị `DUPLICATE`).

## 4. Giới hạn khi kết luận từ dữ liệu doanh thu

- Dữ liệu hiện tại chỉ phản ánh doanh thu gộp của 20 đơn `COMPLETED` hợp lệ (`9,844,400 VND`).
- **Không thể xác định lợi nhuận** vì thiếu giá vốn (COGS), chi phí giao hàng, phí thanh toán, chi phí vận hành, thuế và hoàn trả.
- **Không thể phân bổ ngân sách ưu đãi** vì thiếu dữ liệu chi phí marketing, CAC, ROAS, LTV, biên lợi nhuận và mục tiêu phân bổ.

## 5. Cách sử dụng AI và tự kiểm tra kết quả

- **AI hỗ trợ:** Phân tích đối chiếu đặc tả `DE_BAI.docx`, thiết kế cấu trúc module tách biệt validation/business logic/I/O, viết code `process_orders.py`, `v1.py`, `v2.py`, bộ kiểm thử tự động (`verify_task1.py`, `test_v1.py`, `test_v2.py`), và tổng hợp tài liệu `analysis.md`, `README.md`, `NOTES.md`.
- **Tự kiểm tra:** Toàn bộ script, sample (`sample_v1.json`, `sample_v2.json` qua cả file và `stdin`), và 18 unit/verification tests đều được thực thi trực tiếp trên Python 3.15.2; kết quả thực tế được lưu tại `task1/` và `results/` để đối chiếu độc lập.

## 6. Phần chưa hoàn thành

- Không có phần nào bị bỏ sót trong phạm vi Bài 1, Bài 2, Bài 3 và bộ kiểm thử.
- Việc nén file `.zip` cuối cùng (nếu cần nộp dạng archive) có thể thực hiện trực tiếp từ thư mục gốc sau khi rà soát.
