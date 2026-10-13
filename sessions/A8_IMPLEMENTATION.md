# A8 — PII Gate · IMPLEMENTATION

> Chỉ mở sau [`A8_OVERVIEW.md`](A8_OVERVIEW.md). Fixture: `data/raw/A8/`.
> Code dự kiến: module PII + nối `dispatcher` **trước** bước coi như đưa vào kho bot.
> **Chưa BUILD** cho tới khi GATE A7 xong.

## Mental model (kỹ thuật)

**Invariant:** Có chữ → **Presidio analyze** → nếu dính PII theo policy → **không embed vào index bot** (`ok`/`skip` thể hiện chặn PII). A8 không redact + ACL (C7).

```
text (markdown/OCR)
    → AnalyzerEngine.analyze(text, language=...)
    → nếu có entity PII (PHONE_NUMBER, …) → skip embed
    → không → cho đi tiếp (A9 sau)
```

## Capability status (A8)

| | Hiện tại |
|---|---|
| **Concept Understood** | Có — GATE 2026-10-13 |
| **Implemented** | Có — `pii.py` + gate dispatcher |
| **Tested** | Có — phiếu skip / text sạch pass |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| Text có SĐT/CCCD (fixture) | Gate → không đưa vào index bot | Embed rồi “nhờ bot đừng nói” |
| Không thấy PII | Cho đi tiếp pipeline | Coi đã ingest-ready (thiếu A9) |
| Cần che chữ để lưu | Để **C7** | Tự viết anonymizer lớn trong A8 |
| Form PDF | Không biến A8 thành extractor form | — |

Lib: **Presidio** `AnalyzerEngine.analyze`. Có thể thêm recognizer SĐT/CCCD VN theo docs Presidio — **không** thay bằng mớ regex tự viết.

---

## API (lib làm; user nối)

```python
from presidio_analyzer import AnalyzerEngine

analyzer = AnalyzerEngine()
results = analyzer.analyze(text=text, language="en")  # hoặc cấu hình ngôn ngữ/recognizer VN khi setup
# results: list entity (type, start, end, score)
```

- **Vào:** `str` text. **Ra:** list phát hiện (rỗng = không thấy theo engine hiện tại).
- User viết: `has_pii(results) → bool` và chỗ dispatcher skip.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Dispatcher |
|---|---|---|---|---|
| 1 | `analyze_pii(text)` bọc Presidio | `str` → list entity | Chuỗi có SĐT synthetic → list không rỗng | Chưa nối |
| 2 | `has_pii` / policy đơn giản | list → `bool` | Có PHONE → True; text SOP không PII → False | Chưa nối |
| 3 | Fixture phiếu → lấy text (parse/OCR sẵn có) | path A8 → `str` | `clinic_phieu_khach_co_pii.pdf` ra chữ có số điện thoại giả | Dùng stack hiện có, không engine mới |
| 4 | Nối gate trước “coi như vào kho bot” | text + quyết định → `DispatcherResult` hoặc tương đương | Có PII → không markdown-for-embed / `skip_reason` PII; `ok` không bị hiểu nhầm = ingest-ready | Có |
| 5 | Đối chứng file không PII (SOP digital ngắn hoặc text tự chọn) | cùng gate | Không PII → không bị skip vì PII | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | Bước 1–4 trong scope A8. Không full C7. |
| **Ô vàng** | Phiếu A8 bị chặn khỏi index bot khi detect PII. |
| **Không** | Redact pipeline; JWT; tự train NER; mở A9 heuristics trong A8. |

**Fixture**

| File | Việc |
|---|---|
| `clinic_phieu_khach_co_pii.pdf` | PII synthetic — phải bị gate |

---

## PROVE (gợi ý)

1. Text/phiếu có PII → gate chặn (không đi đường embed bot).
2. Text không PII → không bị chặn bởi lý do PII.
3. Giải thích: A7 `ok` vẫn có thể dính A8 skip — hai cổng khác nhau.

## Tự kiểm

1. A8 chặn gì, C7 làm thêm gì?
2. Vì sao soi PII trên **text**, không phải “trước khi có chữ”?
3. `ok` OCR và “pass PII gate” khác nhau thế nào?
