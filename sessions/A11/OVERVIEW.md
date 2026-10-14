# A11 — RE-EVAL GATE · OVERVIEW

> Đọc trước [`IMPLEMENTATION.md`](IMPLEMENTATION.md). Không code.
> Trước: [`../A10/OVERVIEW.md`](../A10/OVERVIEW.md) · Sau Phase B: [`../B1/OVERVIEW.md`](../B1/OVERVIEW.md).

## A. Big Picture

**Doanh nghiệp:** đã “sửa ingest” (OCR, PII, quality, clean…) nhưng **không đo** thì không biết bot tốt hơn hay tệ hơn. A11 = cổng số: re-ingest corpus → chạy lại golden + Ragas → so **baseline S16**.

```
Corpus sau Phase A (A0–A10 + gates)
  → re-ingest / rebuild store
  → golden dataset (S15) + Ragas (S16)
  → bảng: metric trước vs sau
  → pass có bằng chứng → mở B1
```

## B. Before → Problem → After

| | |
|---|---|
| **Trước** | Eval V1 trên corpus cũ; ingest mới chưa chứng minh. |
| **Vấn đề** | Cảm giác “sạch hơn” ≠ retrieval tốt hơn. |
| **Sau A11** | Có bảng số; quyết định vào B có căn cứ. |

## C. Input → Process → Output

| Vào | Xử lý | Ra |
|---|---|---|
| Store mới + golden + baseline số | Rerun eval hiện có | Bảng so sánh 4 metrics |

**Không:** thiết kế metric mới; đổi chunk strategy (B1); tune hybrid (B2).

## D. Connection Map

| | |
|---|---|
| **A7–A10** | Thay đổi ingest phải hiện trên số A11. |
| **S15/S16** | Tái dùng harness — A11 không viết eval từ zero. |
| **B1** | Chỉ mở khi A11 có bằng chứng (hoặc chấp nhận gap có chủ đích ghi rõ). |
| **B3** | Sau này biến eval thành CI; A11 là lần gate thủ công có số. |

## E. Production Reality

Release gate: metrics không tụt dưới ngưỡng → mới merge / deploy index mới. Demo: bảng markdown / CSV trước-sau.

## F. Demo vs Production

| Demo | Prod |
|---|---|
| Một lần chạy tay so baseline | CI (B3) + canary index |

## G. Gaps

Faithfulness thấp dù ingest sạch → B1/B2 hoặc elective query transforms **sau B2**. Không nhảy RAPTOR ở A11.
