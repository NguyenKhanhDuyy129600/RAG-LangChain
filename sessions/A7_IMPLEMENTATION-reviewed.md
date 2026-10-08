# A7 — OCR & Unicode · IMPLEMENTATION

> Chỉ mở sau khi đã hiểu [`A7_OVERVIEW.md`](A7_OVERVIEW.md). File này = **làm gì trong repo**, không lặp bức tranh lớn.
> Fixture: `data/raw/A7/`. Code chính: `src/ingestion/dispatcher.py` (nhánh `species == "scan"` đang `ocr-stub`).

## Mental model (kỹ thuật)

**Invariant:** Scan = ảnh → **OCR ra chữ** → **NFC**. Trong scope demo A7, `dispatcher.ok` = OCR trả text không rỗng, **không** phải CER và **không** có nghĩa đã được duyệt để ingest. CER chỉ khi có ground truth, nằm ngoài nhánh ok.

```
path PDF scan
    → OCR (Docling đã có trong cascade)
    → unicodedata.normalize("NFC", text)
    → ok nếu có chữ (không stub, không rỗng)
Lab, tách riêng: nếu có reference → jiwer.cer(reference, hypothesis)
```

## Capability status (A7)

Không đánh đồng.

| | Hiện tại |
|---|---|
| **Concept Understood** | **Chưa xác nhận** — AI đã viết/review overview không chứng minh user đã hiểu; xác nhận qua giải thích data flow sau khi học |
| **Implemented** | Chưa — scan vẫn `ocr-stub` |
| **Tested** | Chưa |
| **Production-ready** | Chưa — và pass test fixture cũng không tự thành mức này |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| `probe` = scan / không text layer | OCR → text | `page.get_text()` như digital rồi tưởng đủ |
| Sau OCR | NFC | So hai chuỗi “ệ” khác mã như khác chữ |
| Có ground truth | `jiwer.cer` trong script lab | Đưa CER vào `dispatcher.ok` của file không có đáp án |
| File scan mới | `ok=True` khi OCR trả chữ không rỗng, đã NFC | Coi `ok` = “đủ chất lượng ingest” |
| Watermark trên **scan** | Biết OCR có thể dính chữ đè | Regex A6 “xóa watermark ảnh” |

Chọn **một** engine. Ưu tiên Docling đã có trong cascade. **Kiểm tra cấu hình thực tế đã bật OCR cho scan**, engine có hỗ trợ tiếng Việt và file test thực sự trả text từ ảnh (không phải text layer). Không mặc định rằng `converter.convert(path)` luôn bật/cấu hình OCR đúng. Nếu stack hiện có đủ thì **không** thêm Tesseract/Paddle cho có.

---

## API (lib làm; user nối)

**OCR — ưu tiên stack đang dùng (chỉ minh họa API; kiểm tra cấu hình OCR của converter trong repo)**

```python
# Docling (converter đã có trong dispatcher)
result = converter.convert(path)
text = result.document.export_to_markdown()
```

```python
# Phương án 2 nếu Docling không ra chữ scan
# pytesseract.image_to_string(image, lang="vie")
```

- **Vào:** `Path` PDF/ảnh. **Ra:** `str` (chữ đoán được).

**NFC**

```python
import unicodedata

def to_nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)
```

- **Vào/ra:** `str` → `str` cùng mặt chữ, một dạng mã. Không hứa embedding sẽ đổi.

**CER** — không tự viết edit distance

```python
from jiwer import cer

error_rate = cer(reference, hypothesis)
# 0.0 = khớp; 0.4 ≈ sai 40% ký tự
```

- **Vào:** `reference`, `hypothesis`. **Ra:** `float` chỉ khi có `reference`.
- Không có ground truth → không gọi. Không dùng số này để set `dispatcher.ok`.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Dispatcher |
|---|---|---|---|---|
| 1 | `to_nfc` | `str` → `str` NFC | Chuỗi NFD và NFC so bằng nhau sau hàm; mã trước/sau có thể khác | Chưa nối |
| 2 | `ocr_scan` — một engine, kiểm tra OCR được bật | `Path` scan → `str` | `clinic_scan_mo.pdf` không có text layer nhưng OCR ra chữ; log rõ nếu engine lỗi/ra rỗng | Chưa nối |
| 3 | `cer_against_gold` | `(reference, hypothesis)` → `float` | Reference và hypothesis phải là **cùng đoạn/trang**, cùng bước normalize trước khi so; thiếu reference thì không chạy | **Không** nối. Script lab / `__main__` thôi |
| 4 | Nhánh `species == "scan"` | Path scan → `DispatcherResult` | Before: `ocr-stub`, `ok=False`. After: `markdown` có chữ, `ok=True` **không cần gold** | Có — thay stub. `ok` chỉ là extraction-success; **kiểm tra downstream không tự coi đây là PII/quality approved** |
| 5 | In CER cạnh kết quả dispatcher (cùng file, nếu có vài dòng gold) | Hai số/chuỗi tách | Thấy CER in riêng; tắt gold thì dispatcher vẫn `ok` như bước 4 | Vẫn không đọc CER |

## Deliverable

| | |
|---|---|
| **Code** | Bước 1–4. CER chỉ bước 3 và 5. Scan không còn `ocr-stub`. `ok` không lấy từ CER. |
| **Ô vàng** | `clinic_scan_mo.pdf` ra text (không stub rỗng). NFC trên font lỗi hoặc chuỗi demo. CER in được trên cặp nhỏ. |
| **Không** | Train OCR; engine thứ hai nếu cái một đủ; PII; per-page toàn bộ sách (A10). |

**Fixture → mô phỏng gì (đừng biến thành luật mọi file)**

| File trong `data/raw/A7/` | Việc |
|---|---|
| `clinic_scan_mo.pdf` | 0 text layer, ảnh mờ — OCR phải chạy |
| `clinic_font_loi_tieng_viet.pdf` | Lệch NFD/NFC |
| `ocr_rac_clinic.txt` / `clinic_ocr_output_raw.txt` | Ví dụ chữ OCR bẩn cho **lab CER** nếu có đáp án — không phải luật `ok=False` trên dispatcher |
| `clinic_scan_watermark.pdf` | Scan + tem đè — biết giới hạn, không bắt xóa ảnh |
| Gold nhỏ (nếu có / tự gõ vài dòng) | Chỉ để CER lab, không phải “mọi scan có đáp án” |

Dispatcher `__main__` vẫn trỏ `data/raw/<tên>.pdf` kiểu cũ — A7 dùng `data/raw/A7/clinic_scan_mo.pdf` (hoặc sửa path khi cắm).

---

## PROVE

1. **Before:** scan → `ok=False`, `ocr-stub`.  
2. **After:** cùng file, không đưa gold → có chữ, `ok=True`.  
3. **Lab:** một cặp có ground truth in CER. CER không đổi `ok` của bước 2.  
4. **NFC:** trước/sau mã có thể khác; so chuỗi sau `to_nfc` thì khớp.  
5. **Boundary:** xem luồng downstream của `DispatcherResult.ok`; không đưa scan có PII/chất lượng chưa kiểm tra vào kho chỉ vì OCR đã trả chữ.

Code mẫu khi dạy: **for / if / biến**, không comprehension lần đầu.

---

## 3 câu tự kiểm (sau khi đã teach, không pre-test)

1. Scan khác digital ở chỗ nào — vì sao không `get_text()` rồi xong?  
2. NFC chuẩn hóa mã Unicode để so chuỗi. Nó không đảm bảo embedding đổi.  
3. CER = 0 và 0.4 nghĩa là gì? Vì sao file scan mới không dùng CER để set `dispatcher.ok`? `ok` đang nghĩa là gì?

GATE session: hiểu scope trên + “CER lab ≠ kiểm mọi file live” (overview mục F/G).
