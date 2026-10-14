# A10 — Long Docs & Cost Ledger · OVERVIEW

> Đọc trước [`IMPLEMENTATION.md`](IMPLEMENTATION.md). Không code.
> Map: cascade A0 đang `page-0` → A10 mở **per-unit** trên tài liệu dài.
> Trước: [`../A9/OVERVIEW.md`](../A9/OVERVIEW.md) · Sau: [`../A11/OVERVIEW.md`](../A11/OVERVIEW.md).

## A. Big Picture

**Doanh nghiệp:** SOP 80 trang, bảng giá nhiều sheet, site nhiều URL. Ingest cả cục một lần → hoặc trả phí oan (mọi trang đi T3), hoặc một trang lỗi làm hỏng cả file, hoặc **dán hai bảng khác nghĩa thành một** vì “cùng schema cột”.

**A10 thêm:** (1) route **từng đơn vị** (page / sheet / URL) qua cascade đã có; (2) **cost ledger** — đơn vị nào tier nào, tổng chi phí; (3) luật bảng nhiều trang: không `concat` mù.

```
File dài
  → tách unit (page-0, page-1, …)
  → mỗi unit: probe → cascade (A0…) → PII (A8) → quality (A9)
  → ghi ledger {unit, tier, cost, ok, skip_reason}
  → báo cáo groupby tier
```

## B. Before → Problem → After

| | |
|---|---|
| **Trước** | Dispatcher chủ yếu page-0; chưa báo cáo chi phí theo tier trên corpus dài. |
| **Vấn đề** | Không biết tiền/thời gian đi đâu; bảng kéo trang vs hai bảng liên tiếp bị trộn. |
| **Sau A10** | Per-unit + ledger có số; bảng: một `Table` → một `DataFrame` trừ khi chứng minh cùng section. |

## C. Input → Process → Output

| Vào | Xử lý | Ra |
|---|---|---|
| Corpus dài (fixture script khi tới bài) | Vòng for từng unit gọi stack ingest hiện có | List kết quả + `DataFrame` ledger |
| Bảng multi-page | Quyết định stitch vs tách (caption/section) | Không trộn hai bảng khác nghĩa |

**Không phải A10:** async song song; đổi metric Ragas (A11); Text-to-SQL (C6).

## D. Connection Map

| Liên hệ | Vì sao |
|---|---|
| **A0** | Cascade 4 tier — A10 chạy **nhiều unit**, không thiết kế tier mới. |
| **A3** | Trả nợ stitch bảng; case 2 user chốt: cùng cột ≠ cùng bảng. |
| **A8/A9** | Mỗi unit vẫn qua PII + quality trước khi coi embed-able. |
| **A11** | Corpus dài sau A10 mới re-eval có nghĩa. |
| **C4** | Versioning file — khác per-page routing. |

## E. Production Reality

Họ log cost/latency theo document_id + page; budget cap; fail một page không hủy cả job (policy). Demo: ledger in ra, chưa queue production.

## F. Demo vs Production

| Demo A10 | Production |
|---|---|
| Fixture dài tạo script; groupby pandas | Pipeline + billing real; retry/quarantine |
| Báo cáo in console | Dashboard / alert ngân sách |

## G. Gaps

| Gap | Học ở |
|---|---|
| Số retrieval sau corpus mới | **A11** |
| Parallel workers | Build later / ops |
| RAPTOR tài liệu cực dài | Elective khi trigger |

**Cấm overengineer:** viết lại cascade từ đầu; gọi paid API hàng loạt “cho nhanh”.
