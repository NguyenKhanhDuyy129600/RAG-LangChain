# A9 — Quality Gate + Metadata · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Dùng text/PDF sẵn có trong `data/raw/` (A0 SOP, chuỗi tự tạo).
> Code dự kiến: helper quality + schema metadata; nối `dispatcher` **sau** PII (hoặc trên text đã được phép đi tiếp), **trước** coi như embed.
> **Chưa BUILD** cho tới khi nắm overview (3 tín hiệu).

## Mental model (kỹ thuật)

**Invariant:** Text đã có (và không bị A8 chặn) → **quality gate** → fail thì skip embed; pass thì gắn **metadata 7 field** rồi mới coi unit sẵn sàng đi tiếp pipeline.

```
text
  → empty? / len < min? / garbled_ratio cao?
        → skip_reason kiểu "quality" (ok=False, markdown=None)
  → else
        → IngestMeta(...) gắn kèm kết quả / Document sau này
```

**Fixture số trong demo = mô phỏng, không phải luật ngành.**

## Capability status (A9)

| | Hiện tại |
|---|---|
| **Concept Understood** | Có — GATE 2026-10-15 |
| **Implemented** | Có — `quality.py` + gate dispatcher |
| **Tested** | Có — file sạch pass + metadata; tự kiểm 3/3 |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| Text rỗng / chỉ whitespace | Skip quality | Embed “cho có” |
| Text quá ngắn (dưới min demo) | Skip quality | Coi mọi chuỗi ngắn đều vô giá trị mãi mãi |
| Tỷ lệ ký tự lạ / replacement cao | Skip garbled | Train model phát hiện rác |
| Text ổn | Gắn 7 field metadata | Implement `qty×price` trong A9 |
| Cần đúng tiền hóa đơn | Để **Auto Fill v0** | Nhét cross-field vào quality gate |

Lib: **pydantic** `BaseModel` cho schema. Heuristic quality = Python thuần (đếm độ dài / ký tự).

---

## API (lib + glue)

**Metadata 7 field (roadmap):**

| Field | Ý |
|---|---|
| `source` | tên file / nguồn |
| `unit` | đơn vị (vd `page-0`) |
| `tier` | T0–T3 |
| `species` | digital / scan / … |
| `section` | section nếu có; demo có thể `""` hoặc `"body"` |
| `ingest_date` | ngày ingest (ISO date) |
| `pii_ok` | bool — unit này không bị chặn PII (A8 đã pass hoặc N/A) |

```python
from pydantic import BaseModel
from datetime import date

class IngestMeta(BaseModel):
    source: str
    unit: str
    tier: str
    species: str
    section: str
    ingest_date: date
    pii_ok: bool
```

**Quality (user viết ngưỡng):** ví dụ `min_chars`, `max_garbled_ratio` — chọn số trên fixture, ghi rõ là demo.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Dispatcher |
|---|---|---|---|---|
| 1 | `quality_ok(text) → bool` (+ lý do optional) | `str` → pass/fail | `""` fail; SOP ngắn sạch pass; chuỗi rác fail | Chưa |
| 2 | `IngestMeta` pydantic 7 field | dict/args → model hợp lệ | Thiếu field → lỗi validation | Chưa |
| 3 | Nối: sau PII pass → quality → fail thì skip | text + ngữ cảnh → `DispatcherResult` | skip_reason quality; không wr_md khi fail | Có |
| 4 | Pass quality → metadata có mặt trên kết quả (field mới hoặc object kèm) | result có meta | In được 7 field cho 1 file sạch | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | Bước 1–4 trong scope A9. Không Auto Fill. |
| **Ô vàng** | Text rác/rỗng không đi embed; unit sạch có metadata 7 field. |
| **Không** | `qty×price`; versioning C4; đổi A8 policy. |

---

## PROVE (gợi ý)

1. Text rỗng hoặc rác → không đi đường embed (skip quality).
2. Text sạch đủ dài → pass quality + in được 7 field metadata.
3. Nói được: A7 ok / A8 PII / A9 quality / Auto Fill correctness — bốn ý, không gộp.

## Tự kiểm

1. A9 chặn gì mà A8 không chặn?
2. Vì sao `pii_ok` nằm trong metadata A9?
3. Pass A9 có nghĩa hóa đơn đúng tiền không? Vì sao?
