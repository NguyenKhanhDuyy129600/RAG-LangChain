# Auto Fill v0 — IMPLEMENTATION (checkpoint build)

> Chỉ sau OVERVIEW + đã pass **A8** và **A9**. Không dump full solution.

## Invariant

OCR/text → **schema fields** → `validate_invoice` → `ok` chỉ khi cross-field khớp trong dung sai làm tròn; lệch → `needs_review`, **không** tự sửa số.

## Capability status

| | |
|---|---|
| Concept | Chưa — đọc overview + giải thích 3 tín hiệu |
| Implemented / Tested | Chưa tới checkpoint |
| Production-ready | Không |

## Thứ tự làm

| Bước | Component | In → out | Test | Ghi chú |
|---|---|---|---|---|
| 1 | Schema (Pydantic hoặc dict rõ field) | raw/partial → `Invoice` / lines | Thiếu field bắt buộc → reject schema | Tái dùng kiểu A9 pydantic, **schema hóa đơn** khác metadata ingest |
| 2 | Map text/OCR → fields (glue hẹp) | fixture path/text → object | 1 hóa đơn mẫu đủ qty, unit_price, totals | Không LLM bắt buộc |
| 3 | `line_ok`: qty × unit_price ≈ line_total | numbers → bool / violation | Case đúng; case lệch | Dung sai làm tròn nhỏ (ghi rõ trong test) |
| 4 | `invoice_ok`: cộng dòng ± thuế/giảm ≈ total | object → `ok` / `violations` | `2×800k` vs total `1e6` → fail | Không chọn field “đúng” |
| 5 | Lab field accuracy (tuỳ chọn ngắn) | gold fields vs hypot | In bảng đúng/sai từng field | Tách khỏi CER |

## PROVE

1. Hóa đơn khớp → validate pass.  
2. Cross-field lệch → `needs_review`, không `ok=True`.  
3. Giải thích: A7 `ok` vẫn có thể fail bước 4.

## Không làm ở v0

Redact C7; Text-to-SQL; batch parallel; thêm session credit.
