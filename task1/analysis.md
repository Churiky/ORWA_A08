# Phân tích dữ liệu & Đối chiếu báo cáo -- Bài 1

## 1. Số liệu và kết luận của báo cáo ban đầu (`report.txt`)

`report.txt` ghi:
> `Báo cáo nháp: số dòng = 50; doanh thu = 21,160,156 VND (cộng trực tiếp cột amount). Kết luận: khách hàng có doanh thu cao nhất là khách hàng có lợi nhuận cao nhất; nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó.`

## 2. Kết quả tính lại từ `orders.csv` theo đúng quy tắc

Sau khi chạy [process_orders.py](process_orders.py) trên [orders.csv](../orders.csv):

- **Tổng số dòng dữ liệu nguồn:** 50 dòng (dòng 2 đến dòng 51; dòng 1 là header).
- **Số đơn hợp lệ (`valid_orders`):** **20** đơn (lưu trong `clean.csv`).
- **Số dòng bị loại:** **30** dòng (lưu trong `excluded.csv`), phân bố theo lý do ưu tiên:
  - `STATUS` (không phải `COMPLETED`): **22** dòng
  - `DUPLICATE` (trùng `order_id`): **5** dòng (dòng 8 `O012`, dòng 29 `O001`, dòng 41 `O002`, dòng 48 `O030`, dòng 50 `O006`)
  - `MISSING_AMOUNT` (thiếu `amount`): **1** dòng (dòng 3 `O012`)
  - `NEGATIVE_AMOUNT` (`amount < 0`): **1** dòng (dòng 20 `O018`, `amount = -100`)
  - `CURRENCY` (tiền tệ không hỗ trợ): **1** dòng (dòng 16 `O024`, `200 EUR`)
- **Tổng doanh thu hợp lệ (`revenue_vnd`):** **9,844,400 VND** (đã quy đổi đơn `O006` dòng 46: `28 USD × 24,800 = 694,400 VND`; đơn `O030` dòng 36 với `amount = 0` vẫn được giữ hợp lệ).

### Doanh thu theo khách hàng (`revenue_by_customer`)

| Mã khách hàng | Doanh thu hợp lệ (VND) |
| :--- | ---: |
| **C01** | **1,860,000** |
| C02 | 1,690,000 |
| C07 | 1,684,400 |
| C04 | 1,670,000 |
| C03 | 1,300,000 |
| C06 | 950,000 |
| C05 | 690,000 |
| **Tổng cộng** | **9,844,400** |

## 3. Giải thích các sai sót trong `report.txt`

Báo cáo ban đầu sai lệch **11,315,756 VND** (`21,160,156 - 9,844,400`) và sai về phương pháp tính vì các nguyên nhân cụ thể sau:

1. **Đánh đồng số dòng với số đơn hợp lệ:** Báo cáo ghi `số dòng = 50`, thực tế chỉ có **20** đơn hợp lệ; 30 dòng còn lại bị loại.
2. **Cộng cả các đơn chưa hoàn thành (`STATUS`):** 22 dòng có trạng thái `CANCELLED`, `PENDING`, `REFUNDED` vẫn bị cộng vào tổng doanh thu.
3. **Cộng cả các bản ghi trùng lặp (`DUPLICATE`):** Các đơn trùng như `O001` (dòng 29, `130,000`), `O002` (dòng 41, `180,000`), `O006` (dòng 50, `28 USD`) bị cộng 2 lần.
4. **Cộng cả số tiền âm và ngoại tệ chưa quy đổi:**
   - Dòng 20 (`O018`, `-100 VND`) bị cộng trực tiếp.
   - Dòng 16 (`O024`, `200 EUR`) là tiền tệ không được hỗ trợ nhưng vẫn bị cộng `200` vào tổng VND.
   - Dòng 46 và 50 (`O006`, `28 USD` mỗi dòng) bị cộng trực tiếp thành `28 + 28 = 56` thay vì chỉ giữ dòng 46 và quy đổi `28 × 24,800 = 694,400 VND`.
   *(Lưu ý: chính phần `-100 + 200 + 28 + 28 = 156` giải thích đuôi `...156` trong con số `21,160,156` của báo cáo nháp.)*

## 4. Khách hàng có doanh thu cao nhất

- **Mã khách hàng:** `C01`
- **Tổng doanh thu hợp lệ:** `1,860,000 VND`

## 5. Đánh giá khả năng xác định lợi nhuận và phân bổ ngân sách

### Có thể xác định lợi nhuận từ dữ liệu hiện tại không?
**Không.** Dữ liệu hiện tại (`orders.csv`) chỉ ghi nhận doanh thu gộp (`amount`, `currency`) của các đơn hàng, hoàn toàn không có thông tin chi phí. Doanh thu cao nhất không đồng nghĩa với lợi nhuận cao nhất (một khách hàng có thể mua các sản phẩm biên lợi nhuận thấp, dùng nhiều khuyến mãi hoặc phát sinh chi phí giao hàng/hoàn trả cao).

### Có thể đưa ra phân bổ ngân sách đáng tin cậy từ dữ liệu hiện tại không?
**Không.** Kết luận *"nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó"* trong `report.txt` là thiếu cơ sở định lượng và rủi ro cao:
- Không biết hiệu quả tăng trưởng biên (incremental lift) nếu dồn 100% ngân sách vào một khách hàng duy nhất.
- Không có dữ liệu chi phí thu hút/giữ chân khách hàng, tần suất mua lại hay tiềm năng dài hạn của các khách hàng khác (`C02` 1,690,000 VND, `C07` 1,684,400 VND, `C04` 1,670,000 VND đều rất sát `C01`).

### Dữ liệu cần bổ sung
Để tính lợi nhuận và hỗ trợ quyết định phân bổ ngân sách, cần bổ sung:
1. **Giá vốn hàng bán (COGS)** theo sản phẩm hoặc theo từng đơn hàng.
2. **Chi phí vận hành & giao dịch:** chi phí đóng gói, vận chuyển, phí cổng thanh toán, chi phí xử lý hoàn/huỷ.
3. **Thuế, chiết khấu & điều chỉnh doanh thu:** VAT, voucher/khuyến mãi đã áp dụng, chính sách ghi nhận doanh thu.
4. **Chi tiết đơn hàng:** mã sản phẩm, số lượng, đơn giá bán, biên lợi nhuận theo nhóm hàng.
5. **Dữ liệu marketing & hiệu quả kênh:** chi phí theo kênh/chiến dịch, tỷ lệ chuyển đổi (conversion), CAC, ROAS, LTV và khung thời gian đo lường.
6. **Mục tiêu & ràng buộc ngân sách:** ngân sách tổng, mục tiêu (tối đa hoá lợi nhuận ngắn hạn hay giữ chân/mở rộng tệp khách), ngưỡng tối thiểu/tối đa cho từng phân khúc.

## 6. Cách đối chiếu kết quả

Kết quả được kiểm chứng tự động và độc lập qua [verify_task1.py](verify_task1.py):
- Kiểm tra bảo toàn số dòng: `50 = 20 (clean) + 30 (excluded)`.
- Kiểm tra không có `order_id` lặp trong `clean.csv` và giữ đúng lần xuất hiện đầu tiên.
- Kiểm tra lại từng dòng hợp lệ từ `orders.csv` (trạng thái `COMPLETED`, quy đổi `USD × 24,800`, giữ `amount = 0`).
- Tính độc lập tổng `clean.csv` và tổng `revenue_by_customer`, đối chiếu khớp với `summary.json` (`9,844,400 VND`).
