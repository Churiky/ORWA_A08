# ORWA -- Mã đề A08

## 1. Tổng quan project và các phần đã hoàn thành

Repository chứa bài làm hoàn chỉnh cho cả 3 phần của đề **ORWA -- A08** (nguồn đặc tả: `DE_BAI.docx`):

- **Bài 1 (Làm sạch dữ liệu đơn hàng & sửa báo cáo):** Xử lý `orders.csv` theo đúng thứ tự ưu tiên loại (`DUPLICATE` > `STATUS` > `MISSING_AMOUNT` > `NEGATIVE_AMOUNT` > `CURRENCY`), quy đổi `USD` (`× 24,800`), xuất `clean.csv`, `excluded.csv`, `summary.json`, phân tích sai lệch `report.txt` trong `task1/analysis.md` và kiểm chứng độc lập bằng `task1/verify_task1.py`.
- **Bài 2 (Thanh toán v1):** Chương trình `task2/v1.py` đọc mảng JSON từ file hoặc `stdin`, validate chặt kiểu số nguyên (`0..1,000,000,000`, loại `bool`), tính chiết khấu tự động (`11%` floor, trần `105,000` khi `subtotal > 560,000`), miễn phí giao hàng (`subtotal >= 1,140,000`), `voucher_discount = 0`, cô lập lỗi từng đơn (`INVALID_INPUT`), kèm bộ test `task2/tests/test_v1.py`.
- **Bài 3 (Thanh toán v2):** Chương trình `task3/v2.py` bổ sung `eligible` (`0 <= eligible <= subtotal`), chuyển điều kiện và tính chiết khấu sang `eligible`, giữ nguyên miễn phí giao hàng và `total` theo `subtotal`, kèm bộ test `task3/tests/test_v2.py` và kiểm thử tương thích ngược với v1 khi `eligible = subtotal`.

## 2. Runtime và dependencies

- **Ngôn ngữ / Runtime:** Python `3.15.2` (chỉ sử dụng thư viện chuẩn: `csv`, `json`, `sys`, `pathlib`, `unittest`, `subprocess`, `tempfile`).
- **Cài đặt dependency ngoài:** Không cần cài đặt thêm gói nào.

## 3. Cấu trúc thư mục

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
│   ├── verify_task1.py         # Kiểm thử đối chiếu độc lập Bài 1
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

## 4. Cách chạy Bài 1

Chạy từ thư mục gốc `A08`:

```powershell
python task1/process_orders.py
```

Kết quả được tạo/cập nhật tại:
- `task1/clean.csv`
- `task1/excluded.csv`
- `task1/summary.json`

## 5. Cách chạy v1 từ file

```powershell
python task2/v1.py sample_v1.json
```

## 6. Cách chạy v1 từ stdin

```powershell
Get-Content sample_v1.json -Raw | python task2/v1.py
```

## 7. Cách chạy v2 từ file

```powershell
python task3/v2.py sample_v2.json
```

## 8. Cách chạy v2 từ stdin

```powershell
Get-Content sample_v2.json -Raw | python task3/v2.py
```

## 9. Cách chạy toàn bộ test

```powershell
python -m unittest discover -s task1 -p "verify_*.py" -v
python -m unittest discover -s task2/tests -p "test_*.py" -v
python -m unittest discover -s task3/tests -p "test_*.py" -v
```

Tổng cộng **18 tests** (3 tests Bài 1 + 8 tests Bài 2 + 7 tests Bài 3).

## 10. Vị trí output thực tế và cách kiểm tra

- **Kết quả Bài 1:** `task1/clean.csv`, `task1/excluded.csv`, `task1/summary.json` và phân tích chi tiết tại `task1/analysis.md`.
- **Kết quả chạy mẫu v1 & v2:** `results/v1_output.json` và `results/v2_output.json`.
- **Log chạy test thực tế:** `results/test_results.txt`.

> **Lưu ý xử lý lỗi cấu trúc CLI (ngoài schema JSON hợp lệ):** Nếu input không phải JSON hợp lệ hoặc JSON root không phải mảng (`[...]`), `v1.py` và `v2.py` in thông báo lỗi ra `stderr` và thoát với mã lỗi `1`. Đây là xử lý kỹ thuật ở tầng CLI cho đầu vào ngoài schema, không phải response nghiệp vụ `INVALID_INPUT` của từng đơn hàng.
