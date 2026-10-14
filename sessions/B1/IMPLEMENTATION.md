# B1 — Chunking A/B · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Corpus = sau A11. Eval = golden + Ragas sẵn (S16/A11).
> **Chưa BUILD** cho tới khi A11 pass và nắm overview (chọn theo số, không cảm giác).
> Prev: [`../A11/brief.md`](../A11/brief.md) · Next: [`../B2/brief.md`](../B2/brief.md)

## Mental model (kỹ thuật)

**Invariant:** Cùng documents + cùng golden → **chỉ đổi cách chunk** → đo Ragas → **winner = biến thể số tốt hơn** (so baseline A11 và so nhau). Không RAPTOR. Không đổi hybrid/rerank trong B1 (để B2).

```
docs (corpus A11)
  → biến thể A: parent-child
  → biến thể B: contextual prefix
  → biến thể C: SemanticChunker
  → mỗi biến thể: index → chạy eval Ragas
  → bảng số → chọn 1 config khóa
```

Số fixture / ngưỡng demo = **mô phỏng quyết định**, không phải luật ngành.

## Capability status (B1)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa — xác nhận khi giải thích được vì sao A/B chunk cần metric |
| **Implemented** | Chưa (nền chunk V1 có; 3 biến thể A/B chưa) |
| **Tested** | Chưa |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| Ba biến thể cho số khác nhau | Chọn winner theo metric đã chốt (vd context_precision / faithfulness — cùng bộ A11) | Chọn vì “chunk trông sạch” |
| Một biến thể hơn baseline A11, hai kém | Giữ biến thể hơn; ghi rõ số | Gộp cả ba vào production “cho đủ” |
| Muốn cây tóm tắt đa tầng | Để elective **RAPTOR** khi có trigger | Làm RAPTOR trong B1 |
| Retrieval vẫn kém sau winner | Sang **B2** tune hybrid+rerank | Nhảy query rewrite trước B2 |

Lib: LangChain `ParentDocumentRetriever`, splitter + prefix thủ công (header → chunk), `SemanticChunker` (experimental / text splitter semantic). Eval: pipeline Ragas đã có.

---

## API (lib làm; user nối + đo)

**Parent-child (ý gọi — không dump full solution):**

```python
from langchain.retrievers import ParentDocumentRetriever
# child_splitter / parent_splitter + vectorstore + docstore
# retriever.add_documents(docs)
# retriever.invoke(query)  # retrieve theo child, trả context parent theo config
```

**Contextual prefix (glue explicit):**

```python
prefixed_chunks = []
for chunk in child_chunks:
    header = chunk.metadata.get("section") or chunk.metadata.get("source") or ""
    text = chunk.page_content
    if header:
        text = header + "\n\n" + text
    # giữ metadata; tạo Document mới với text đã prefix — user viết vòng for rõ
    prefixed_chunks.append(...)  # không one-liner
```

**Semantic chunk:**

```python
from langchain_experimental.text_splitter import SemanticChunker
# SemanticChunker(embeddings).split_documents(docs)
```

- **Vào:** list Document đã ingest. **Ra:** list chunk / retriever sẵn retrieve.
- User viết: runner 3 biến thể + gọi eval + bảng so sánh (DataFrame hoặc markdown table).

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Pipeline |
|---|---|---|---|---|
| 1 | Baseline: ghi lại số A11 (hoặc re-run 1 lần trên chunk hiện tại) | — → hàng baseline | Có 4 metrics Ragas | Đọc số đã có |
| 2 | Biến thể parent-child trên cùng docs | docs → store/retriever A | Retrieve được parent khi hỏi section chi tiết | Index tách / tag rõ |
| 3 | Biến thể contextual prefix | docs → chunks có header đầu đoạn | Spot-check 1 chunk có prefix | Index B |
| 4 | Biến thể SemanticChunker | docs → chunks semantic | Số chunk ≠ fixed-size cũ (thường) | Index C |
| 5 | Chạy Ragas 3 biến thể + bảng so baseline | 3 hàng số | Có before/after; chọn winner viết vào note/config | Eval harness S16/A11 |
| 6 | Khóa winner vào đường ingest→chunk mặc định (config hoặc 1 chỗ gọi) | config | Re-run 1 lần = số winner | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | 3 biến thể chạy được + bảng số + config winner. |
| **Ô vàng** | Winner được chọn **chỉ** từ metric, có ghi rõ số so A11. |
| **Không** | RAPTOR; query transforms; retune RRF/rerank (B2); CI pytest đầy đủ (B3). |

---

## PROVE (gợi ý)

1. Có bảng ≥ baseline + 3 biến thể (hoặc baseline + 3) với cùng bộ metric.
2. Nêu winner và **một** lý do số (metric nào thắng), không lý do thẩm mỹ.
3. Giải thích: đổi chunk ≠ đã chứng minh retrieval params tối ưu (còn B2).

## Tự kiểm

1. Vì sao B1 khóa đến sau A11?
2. Parent-child khác contextual prefix chỗ nào trên data flow?
3. Khi nào mới được đụng RAPTOR / query rewrite — không phải B1?
