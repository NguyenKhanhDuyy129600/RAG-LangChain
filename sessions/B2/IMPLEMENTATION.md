# B2 — Retrieval Regression · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Dùng chunk winner B1 + mốc số A11.
> Code nền: `src/pipeline/retriever.py` (BM25, `rrf_fuse`), `reranker.py`, eval S16/A11.
> **Chưa BUILD** tới khi B1 đã chọn winner và nắm regression.
> Prev: [`../B1/brief.md`](../B1/brief.md) · Next: [`../B3/brief.md`](../B3/brief.md)

## Mental model (kỹ thuật)

**Invariant:** Cùng golden + cùng chunk strategy đã khóa → chỉnh **tham số retrieve** (k BM25, k vector, RRF, top sau rerank…) → metric **không thấp hơn mốc A11** (hoặc cải thiện có ghi). Không đổi sang query transforms trong B2.

```
query
  → bm25_search(docs, query, top_n=...)
  → vector_search(..., top_n=...)
  → rrf_fuse(list_bm25, list_vector)  # có thể fuse nhiều lần theo code hiện có
  → reranker(hybrid_docs, query)
  → ask / collect → Ragas
  → so hàng số với A11
```

## Capability status (B2)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa — xác nhận khi giải thích được vì sao phải so A11 |
| **Implemented** | Nền hybrid+rerank V1 có; retune trên corpus/chunk mới chưa |
| **Tested** | Chưa (regression B2) |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| Số < mốc A11 sau đổi chunk | Retune k / fuse / rerank top; đo lại | Im lặng ship |
| Một config ≥ A11, một config đẹp tay nhưng tụt | Giữ config ≥ A11 | Chọn theo cảm giác độ dài context |
| Metric vẫn kẹt sau vài cấu hình hợp lý | Ghi nhận → cân nhắc elective **sau B2** | Nhét HyDE vào B2 ngay |
| Muốn CI tự fail | Để **B3** | Viết full harness trong B2 (đủ đo tay + bảng) |

Lib/code sẵn: `rank_bm25.BM25Okapi`, `rrf_fuse`, Cohere `rerank` (hoặc wrapper `reranker`). User chỉnh **tham số + chỗ gọi**, không viết lại thuật toán RRF.

---

## API (lib làm; user nối + đo)

```python
from rank_bm25 import BM25Okapi
# token hóa từng chunk → BM25Okapi(tokenized_chunks_list)
# scores = bm25.get_scores(query_tokens) → lấy top_n Document

# rrf_fuse(ranked_list_a, ranked_list_b) → list Document đã gộp rank
# reranker(docs, question) → list Document đã xếp lại
```

- **Vào:** query + corpus chunks đã index. **Ra:** list Document context.
- User viết: vòng thử config (explicit `for` / bảng cấu hình), gọi eval, so sánh số với A11.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Pipeline |
|---|---|---|---|---|
| 1 | Chốt mốc: ghi số A11 (và số sau B1 nếu khác) | — → hàng baseline | Có số cụ thể | Đọc bảng |
| 2 | Chạy retrieve hiện tại trên chunk winner | golden → metrics | 1 hàng “as-is” | Eval sẵn |
| 3 | Đổi có kiểm soát: top_n BM25 / vector / sau RRF / rerank | vài config | Mỗi config một hàng số | Không đụng splitter |
| 4 | Chọn config ≥ mốc A11 (ưu tiên cải thiện có chủ đích) | bảng → config khóa | Không regression | Ghi config |
| 5 | Spot-check 2–3 câu golden: context còn đúng nguồn | query → chunks | Không chỉ nhìn average | Thủ công ngắn |

---

## Deliverable

| | |
|---|---|
| **Code** | Config retrieve đã tune + cách chạy eval ra bảng so A11. |
| **Ô vàng** | Chứng minh **không tụt** so A11 trên bộ metric đã dùng. |
| **Không** | Query rewrite/HyDE; đổi embedding model toàn kho; CI pytest (B3). |

---

## PROVE (gợi ý)

1. Bảng: mốc A11 vs as-is vs config thắng — có kết luận không regression.
2. Trace 1 câu: BM25 list → vector list → RRF → rerank (input/output từng bước, không cần full dump).
3. Nêu điều kiện mới được học query transforms (sau B2, metric kẹt).

## Tự kiểm

1. B2 khác B1 chỗ nào — đổi **cái gì** trong pipeline?
2. “Không regression vs A11” nghĩa là metric thế nào?
3. Vì sao chưa làm query rewriting trong B2?
