# A10 — Long Docs & Cost Ledger · IMPLEMENTATION

> Sau [`OVERVIEW.md`](OVERVIEW.md). Tái dùng `dispatch_pdf` / gates A8–A9 — **không** copy cascade mới.
> Fixture dài: tạo bằng script khi tới session (roadmap). Case bảng: PDF có (1) bảng kéo trang (2) bảng thứ hai sau caption mới.

## Mental model

**Invariant:** Mỗi unit đi cascade riêng → ghi một dòng ledger. Bảng: mặc định **một Table = một DataFrame**; chỉ nối khi cùng section/caption có chủ đích.

```
units = list_units(path)   # pages / sheets / …
rows = []
for u in units:
    result = dispatch_unit(u)   # tái dùng stack
    rows.append({unit, tier, cost, ok, skip_reason})
ledger = pd.DataFrame(rows)
report = ledger.groupby("tier")…
```

## Capability status (A10)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa |
| **Implemented** | Chưa (dispatcher còn page-0) |
| **Tested** | Chưa |
| **Production-ready** | Chưa |

## Quyết định (user viết)

| Tình huống | Làm | Không làm |
|---|---|---|
| Trang N fail gate | Ghi ledger skip; xử lý unit khác | Hủy cả file im lặng không log |
| Hai bảng cùng cột, caption khác | Tách hai DataFrame | `pd.concat` mù |
| Một bảng kéo 2 trang, cùng section | Stitch có chủ đích (A3) | Luôn tách hoặc luôn dán |

## API

- Tái dùng: `dispatch_pdf` / probe / PII / quality.
- Ledger: `list[dict]` → `pd.DataFrame` → `.groupby("tier")`.
- User viết: vòng per-unit + quy tắc stitch bảng + in báo cáo.

## Thứ tự làm

| Bước | Việc | Chứng minh |
|---|---|---|
| 1 | Liệt kê unit từ 1 file dài nhỏ | List page ids |
| 2 | Gọi dispatch từng unit, append ledger | Có dòng tier/cost |
| 3 | `groupby("tier")` in tổng | Bảng số |
| 4 | Case bảng 2 loại | Ô vàng: không trộn hai bảng khác nghĩa |

## Deliverable

Per-unit dispatch + ledger report + luật bảng multi-page. Không A11 eval. Không async.

## PROVE

1. Ledger phân biệt được tier giữa các unit.
2. Hai bảng khác caption không thành một DataFrame.
3. Giải thích: A10 ≠ đo faithfulness (A11).

## Tự kiểm

1. Vì sao page-0 A0 không đủ cho SOP 80 trang?
2. Cùng schema cột có đủ điều kiện concat không?
3. Ledger trả lời câu hỏi gì cho sếp / kế toán chi phí AI?
