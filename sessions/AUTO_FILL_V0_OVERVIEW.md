# Auto Fill v0 — OVERVIEW (checkpoint build)

> Không code. Đọc trước [`AUTO_FILL_V0_IMPLEMENTATION.md`](AUTO_FILL_V0_IMPLEMENTATION.md).
> Clinic RAG vẫn là dự án 1; checkpoint này mở **dự án 2 (hóa đơn)** bản tối thiểu.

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
