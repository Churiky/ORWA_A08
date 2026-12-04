# ORWA -- Mã đề A08

Repository bài làm hoàn chỉnh cho cả 3 phần của đề **ORWA -- A08** (nguồn đặc tả chuẩn: `DE_BAI.docx`).

---

## 1. Môi trường & Dependencies

- **Ngôn ngữ / Runtime:** Python `3.15.2` (chỉ sử dụng thư viện chuẩn: `csv`, `json`, `sys`, `pathlib`, `unittest`, `subprocess`, `tempfile`).
- **Cài đặt dependency ngoài:** Không cần cài đặt thêm bất kỳ thư viện nào.
- **Lưu ý:** Chạy các lệnh dưới đây từ thư mục gốc `A08/`.

---

## 2. Cấu trúc thư mục

```text
A08/
├── DE_BAI.docx                 # Đề bài gốc
├── orders.csv                  # Dữ liệu đầu vào Bài 1 (giữ nguyên)
├── report.txt                  # Báo cáo nháp cần đối chiếu (giữ nguyên)
├── sample_v1.json              # Dữ liệu mẫu Bài 2 (giữ nguyên)
├── sample_v2.json              # Dữ liệu mẫu Bài 3 (giữ nguyên)
├── starter.py                  # File khung ban đầu (giữ nguyên để tham chiếu)
├── task1/
│   ├── process_orders.py       # Script làm sạch dữ liệu Bài 1
│   ├── verify_task1.py         # Kiểm thử đối chiếu độc lập Bài 1 (3 tests)
│   ├── clean.csv               # Các đơn hợp lệ (20 đơn)
│   ├── excluded.csv            # Các dòng bị loại (30 dòng)
│   ├── summary.json            # Tổng hợp doanh thu (9,844,400 VND)
│   └── analysis.md             # Phân tích sai sót report.txt & giới hạn dữ liệu
├── task2/
│   ├── v1.py                   # Chương trình tính thanh toán v1
│   └── tests/
│       └── test_v1.py          # Automated tests cho v1 (8 tests)
├── task3/
│   ├── v2.py                   # Chương trình tính thanh toán v2
│   └── tests/
│       └── test_v2.py          # Automated tests cho v2 & regression v1 (7 tests)
├── results/
│   ├── v1_output.json          # Kết quả chạy thực tế trên sample_v1.json
│   ├── v2_output.json          # Kết quả chạy thực tế trên sample_v2.json
│   └── test_results.txt        # Log chạy toàn bộ 18 automated tests
├── README.md
└── NOTES.md
```

---

## 3. Bài 1 -- Làm sạch dữ liệu đơn hàng & Phân tích báo cáo

### Quy tắc triển khai
- Đọc `orders.csv` theo đúng thứ tự dòng (header là dòng `1`, dữ liệu từ dòng `2`).
- Áp dụng thứ tự ưu tiên lý do loại: `DUPLICATE` > `STATUS` > `MISSING_AMOUNT` > `NEGATIVE_AMOUNT` > `CURRENCY`.
- Giữ lần xuất hiện đầu tiên khi `order_id` trùng; chỉ tính đơn `COMPLETED`; giữ giá trị `0`; quy đổi `USD` theo tỷ giá `1 USD = 24,800 VND`; không tự điền dữ liệu thiếu.

### Đầu vào & Đầu ra
- **Đầu vào:** `orders.csv`, `report.txt`
- **Đầu ra:**
  - `task1/clean.csv` (`order_id,customer_id,revenue_vnd`) — 20 đơn hợp lệ.
  - `task1/excluded.csv` (`row,order_id,reason`) — 30 dòng bị loại.
  - `task1/summary.json` (`valid_orders = 20`, `revenue_vnd = 9,844,400`, `revenue_by_customer`, cao nhất là `C01` với `1,860,000 VND`).
  - `task1/analysis.md` — đối chiếu sai lệch `21,160,156 VND` trong `report.txt`, đánh giá giới hạn lợi nhuận/ngân sách và dữ liệu cần bổ sung.

### Cách chạy & Kiểm thử Bài 1
```powershell
python task1/process_orders.py
python -m unittest discover -s task1 -p "verify_*.py" -v
```

---

## 4. Bài 2 -- Chương trình tính thanh toán v1

### Quy tắc triển khai (`task2/v1.py`)
- Đọc mảng JSON từ file hoặc `stdin` và trả về mảng JSON theo đúng thứ tự phần tử.
- Validate chặt kiểu dữ liệu (`type(val) is int`, từ chối `bool`, chuỗi, `null`, số thập phân) trong khoảng `[0, 1,000,000,000]`; đơn lỗi trả `{"id": ..., "error": "INVALID_INPUT"}` và không làm dừng các đơn khác.
- Chiết khấu tự động: nếu `subtotal > 560,000` thì giảm `11%` (làm tròn xuống `// 100`), tối đa `105,000 VND`; không giảm trên phí giao hàng.
- Miễn phí giao hàng: nếu `subtotal >= 1,140,000` thì `shipping = 0` (xét trên `subtotal` trước giảm).
- `voucher_discount = 0`; `total = subtotal - automatic_discount - voucher_discount + shipping_after_rule`.

### Cách chạy v1 từ file & stdin
```powershell
# Chạy từ file
python task2/v1.py sample_v1.json

# Chạy từ stdin (PowerShell)
Get-Content sample_v1.json -Raw | python task2/v1.py
```

### Kiểm thử Bài 2
```powershell
python -m unittest discover -s task2/tests -p "test_*.py" -v
```

---

## 5. Bài 3 -- Nâng cấp chương trình tính thanh toán v2

### Thay đổi so với v1 (`task3/v2.py`)
- Bổ sung trường đầu vào `eligible`: phải là số nguyên trong khoảng `[0, subtotal]` (từ chối `bool`, chuỗi, `null`, số thập phân, số âm hoặc `eligible > subtotal`).
- **Điều kiện & mức giảm giá chuyển sang dùng `eligible`:** ngưỡng `eligible > 560,000`, tính `11%` của `eligible`, làm tròn xuống và giới hạn trần `105,000 VND`.
- **Miễn phí giao hàng & `total` vẫn dùng `subtotal` đầy đủ:** miễn phí giao hàng khi `subtotal >= 1,140,000`; `total = subtotal - automatic_discount - voucher_discount + shipping_after_rule`.
- Giữ nguyên cấu trúc JSON đầu ra như v1 (không thêm `eligible` vào output) và chứng minh tương thích ngược hoàn toàn với v1 khi `eligible = subtotal`.

### Cách chạy v2 từ file & stdin
```powershell
# Chạy từ file
python task3/v2.py sample_v2.json

# Chạy từ stdin (PowerShell)
Get-Content sample_v2.json -Raw | python task3/v2.py
```

### Kiểm thử Bài 3 (gồm test tương thích ngược với v1)
```powershell
python -m unittest discover -s task3/tests -p "test_*.py" -v
```

---

## 6. Chạy toàn bộ test & Kiểm tra kết quả thực tế

Chạy toàn bộ **18 automated tests** (3 tests Bài 1 + 8 tests Bài 2 + 7 tests Bài 3):

```powershell
python -m unittest discover -s task1 -p "verify_*.py" -v
python -m unittest discover -s task2/tests -p "test_*.py" -v
python -m unittest discover -s task3/tests -p "test_*.py" -v
```

### Vị trí lưu kết quả thực tế
- **Bài 1:** `task1/clean.csv`, `task1/excluded.csv`, `task1/summary.json`, `task1/analysis.md`.
- **Bài 2 & 3 (chạy mẫu):** `results/v1_output.json` (từ `sample_v1.json`) và `results/v2_output.json` (từ `sample_v2.json`).
- **Log chạy toàn bộ test:** `results/test_results.txt`.
- **Ghi chú kỹ thuật, giả định & cách dùng AI:** `NOTES.md`.

> **Lưu ý xử lý lỗi cấu trúc CLI (ngoài schema JSON hợp lệ):** Nếu input không phải JSON hợp lệ hoặc JSON root không phải mảng (`[...]`), `v1.py` và `v2.py` in thông báo lỗi ra `stderr` và thoát với mã lỗi `1`. Đây là xử lý kỹ thuật ở tầng CLI cho đầu vào ngoài schema, không phải response nghiệp vụ `INVALID_INPUT` của từng đơn hàng.
