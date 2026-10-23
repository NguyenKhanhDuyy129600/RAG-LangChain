# Checkpoint — Auto Fill v0

> Tài liệu học thống nhất; các phần tổng quan và thực hành đã được gộp từ bản cũ.

## PHẦN 1 — TỔNG QUAN / WHY

## A. Big Picture

**Doanh nghiệp:** kế toán / lễ tân cần máy đọc hóa đơn scan → dòng hàng + tổng. Sai số tiền đắt hơn “bot trả lời hay”.

**Khác Clinic RAG:** không embed để chat. Lấy **field có schema** rồi **kiểm tra số có khớp nhau không**.

```
Scan / PDF hóa đơn
  → OCR / parse (A7…) → chữ
  → PII? (A8) — phiếu khách ≠ đưa vào bot index
  → quality text? (A9)
  → ★ schema dòng (qty, giá, thuế, tổng)
  → ★ cross-field validate
        ├── khớp → chấp nhận / đi tiếp hệ thống kế toán (sau này)
        └── lệch → needs_review (không đoán field nào sai)
```

## B. Ba tín hiệu — đừng gộp

| Tín hiệu | Session / chỗ | Nghĩa |
|---|---|---|
| OCR / parse success | A7 `ok` | Có chữ |
| PII gate | A8 | Có được phép vào **bot index** không |
| Text quality | A9 | Không rỗng/rác trước embed (Clinic) |
| **Data correctness** | **Auto Fill v0** | `qty×giá`, tổng, thuế… có khớp không |

`2 × 800.000 = 1.600.000` nhưng hóa đơn ghi `1.000.000` → **validation fail**, không phải “OCR chưa chạy”.

## C. Khi mâu thuẫn

Máy **không** tự chọn “tin dòng” hay “tin tổng”.  
Output đúng: `violations` + `needs_review`. Người / quy trình sau (D5 tinh thần) quyết.

## D. CER vs field accuracy

| Đo | Câu hỏi |
|---|---|
| CER (lab) | Ký tự OCR lệch đáp án chữ bao nhiêu? |
| Field accuracy | `unit_price` / `total` đúng số nghiệp vụ chưa? |

Một cái pass không chứng minh cái kia.

## E. Scope v0 vs later

| v0 (checkpoint này) | Full (cycle 4) |
|---|---|
| 1–vài fixture; schema tối thiểu; validate nội bộ | API, Postgres, batch 500 |
| Flag review | Workflow duyệt, idempotency sâu |

**Cấm overengineer:** LLM “sửa hóa đơn”; dual OCR; session riêng chỉ để cross-field.

---

## PHẦN 2 — THỰC HÀNH / BUILD / PROVE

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
