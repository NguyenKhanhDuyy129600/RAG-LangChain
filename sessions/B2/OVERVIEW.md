# B2 — Retrieval Regression · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: ô **[8] Retrieve + trả lời** trên `roadmap_docs/SYSTEM_MAP.md`.
> Prev: [`../B1/brief.md`](../B1/brief.md) · Ref số: [`../A11/brief.md`](../A11/brief.md) · Next: [`../B3/brief.md`](../B3/brief.md)

## A. Big Picture

**Doanh nghiệp đang giải:** sau khi ingest sạch (A) và chunk đã chọn theo số (B1), **tham số retrieve cũ** (top-k BM25, vector, RRF, rerank) có thể không còn khớp corpus/chunk mới → bot tụt chất lượng dù “vẫn hybrid”.

**B2 nằm đâu:** sau **B1** (chunk winner đã khóa). Dựa số **A11** (và số sau B1 nếu đã đo lại) làm mốc **không được tụt**. Trước **B3** (đóng thành CI). B2 **không** dạy lại BM25/RRF từ zero — V1 S9–S12 đã có; đây là **regression + retune trên corpus mới**.

```
Chunk winner (B1) + baseline số (A11 / sau B1)
        │
        ▼
   ★ B2: hybrid BM25 + vector + RRF → rerank
        │     tune nhẹ (k, weights, top_n…)
        ▼
   Metric ≥ mốc A11 (không regression) → khóa retrieve
        │
        ▼
      B3 đóng thành 1 lệnh CI
```

**Nếu không có B2:** giữ knobs V1 trên index mới → có thể mất điểm im lặng; nhảy sang query rewrite sớm chỉ che triệu chứng.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước B2** | Pipeline retrieve V1 (BM25+vector+RRF+rerank) chạy trên dữ liệu/chunk đã đổi. |
| **Vấn đề** | Chưa xác nhận **không tụt** so A11; chưa chỉnh knobs cho phân bố chunk mới. |
| **B2 thêm** | Re-tune có kiểm soát + bảng số chứng minh không regression (hoặc cải thiện có chủ đích). |
| **Sau B2** | Retrieve đã khóa trên corpus+chunk hiện tại. Chưa auto-fail CI (B3). Chưa query transforms. |

```
TRƯỚC                         SAU B2
retrieve knobs V1 + ?         knobs khớp corpus/chunk mới
số có thể tụt im              số ≥ mốc A11 (có bảng)
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải B2 |
|---|---|---|---|
| Vào | Index theo chunk B1 + golden + code retrieve sẵn (`retriever`, `rrf_fuse`, `reranker`) | — | Không đổi splitter trừ khi B1 bắt buộc |
| Xử lý | Chạy hybrid → RRF → rerank; thử vài cấu hình | Đo Ragas / cùng metric A11 | Không HyDE/rewrite (elective sau) |
| Ra | Config retrieve thắng + bằng chứng **không tụt** vs A11 | — | Không pytest CI đầy đủ (B3) |

**Chuỗi retrieve (nhắc data flow)**

```
query
  → BM25 top-k (từ)
  → vector top-k (nghĩa)
  → RRF gộp rank
  → rerank (Cohere / stack hiện có)
  → context → LLM
```

---

## D. Connection Map

| Liên hệ | Vì sao dính B2 |
|---|---|
| **A11** | Mốc regression: faithfulness / context_precision (và bộ metric đã dùng) **không được thấp hơn** không giải thích. |
| **B1** | Chunk đổi phân bố → knobs retrieve cũ có thể lệch; B2 tune **sau** winner. |
| **S9–S12 / code sẵn** | `BM25Okapi`, `rrf_fuse`, `reranker` — tái dùng, không viết lại từ đầu. |
| **B3** | Biến “chạy eval tay” thành **1 lệnh CI** fail-on-drop. |
| **Phase C** | API/Docker… sau khi eval ổn định (sau B3). |
| **Elective query transforms** | Chỉ khi **sau B2** recall/precision vẫn kẹt dù ingest sạch + hybrid+rerank đã tune. |

---

## E. Production Reality

**Phổ biến:** mỗi lần đổi corpus/chunk lớn → regression suite retrieval; chỉnh k/RRF/rerank; freeze config; alert nếu metric drop.

**B2 mức tối thiểu:** retune trên stack hiện có + chứng minh không tụt so A11.

**Trade-off:** tăng k → chậm/nhiễu; rerank chặt → mất recall. Quyết định bằng số trên golden, không bằng một câu hỏi tay.

---

## F. Demo vs Production

| | Session B2 (demo) | Production |
|---|---|---|
| **Build** | Vài cấu hình hybrid+rerank trên clinic golden | Grid search có giới hạn cost; A/B online |
| **Mốc** | Số A11 (+ sau B1 nếu có) | Baseline versioned theo release |
| **Cấm** | Coi “chạy được hybrid” = không regression; học rewrite trước khi tune xong | Rerank API cost thật cần budget |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có B2 | Học ở |
|---|---|
| Đổi code ingest/chunk không ai chạy lại eval | **B3** |
| Metric kẹt dù retrieve đã tune | Elective **query transforms** |
| Serve API / auth / tracing | **Phase C** |
| Câu đa hop / quan hệ entity | Elective GraphRAG / multi-hop (trigger) |

**Overengineer — đừng làm ở B2:** triển khai HyDE/rewrite “cho đủ JD”; thay embedding model cả kho; viết eval CI hoàn chỉnh (B3).

---

Đủ bức tranh → nói được “regression vs A11 nghĩa là gì” rồi [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
