# B1 — Chunking A/B · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: ô **[7] Chunk** trên `roadmap_docs/SYSTEM_MAP.md`.
> Prev: [`../A11/brief.md`](../A11/brief.md) · Next: [`../B2/brief.md`](../B2/brief.md)

## A. Big Picture

**Doanh nghiệp đang giải:** cùng một bộ tài liệu phòng khám đã ingest sạch (sau Phase A + A11), bot vẫn có thể trả lệch vì **cách cắt chunk** sai: cắt giữa SOP → mất ngữ cảnh; chunk quá lớn → nhiễu; chunk quá nhỏ → thiếu header section.

**B1 nằm đâu:** sau **A11** (đã có baseline Ragas trên corpus mới). **Trước** tune retrieval (B2) và đóng CI gate (B3). B1 chỉ đổi **chiến lược chunk**, đo lại cùng golden + Ragas, **chọn 1 biến thể theo số**.

```
Corpus sau A11 (đã re-ingest + có baseline số)
        │
        ▼
   ★ B1: chạy 3 cách chunk → mỗi cách embed/index → Ragas
        │
        └── chọn winner theo metric (không theo “thấy hợp lý”)
                │
                ▼
           B2 tune retrieve trên chunk đã chọn
```

**Nếu không có B1:** giữ chunk V1 cũ trên corpus mới → có thể kéo context_precision / faithfulness xuống mà không biết vì ingest hay vì cắt.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước B1** | A11 đã đo pipeline với chunk nền V1 trên corpus re-ingest. Số baseline đã có. |
| **Vấn đề** | Chưa biết parent-child / prefix header / semantic cắt có **cải thiện số** trên corpus này không. Cảm giác “chunk đẹp” ≠ tốt hơn. |
| **B1 thêm** | Ba biến thể chunk + bảng Ragas cạnh nhau → **một** chiến lược thắng. |
| **Sau B1** | Chunk strategy đã chọn (có bằng chứng). Chưa re-tune BM25/RRF/rerank (B2). Chưa CI fail-on-drop (B3). |

```
TRƯỚC (sau A11)                    SAU B1
chunk V1 + baseline số             3 biến thể đo → 1 winner khóa vào pipeline
                                   (sẵn sàng cho B2)
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải B1 |
|---|---|---|---|
| Vào | Documents/markdown đã ingest (corpus A11) + golden dataset | — | Không viết lại OCR/PII/quality |
| Xử lý | Cùng corpus, **đổi splitter/retriever chunk** | 3 biến thể → store tạm / index riêng → Ragas | Không RAPTOR; không HyDE/rewrite |
| Ra | Bảng số + **quyết định winner** | Metric trước/sau từng biến thể | Không đổi hybrid weights (B2) |

**Ba biến thể (roadmap)**

| Biến thể | Ý một câu |
|---|---|
| Parent-child (`ParentDocumentRetriever`) | Retrieve chunk nhỏ, trả / gắn parent lớn hơn |
| Contextual prefix | Gắn header/section vào đầu mỗi chunk trước embed |
| Semantic (`SemanticChunker`) | Cắt theo biên nghĩa (embedding), không chỉ ký tự cố định |

---

## D. Connection Map

| Liên hệ | Vì sao dính B1 |
|---|---|
| **A11** | Baseline số trên corpus mới — B1 **so với** baseline đó (và giữa 3 biến thể). Không mở B1 trước A11. |
| **A6 / A9** | Clean + quality giảm rác trước chunk; B1 không thay gate chất lượng. |
| **S6/S8 (V1)** | Lý thuyết chunk đã học — B1 là **thí nghiệm có đo**, không dạy lại toàn bộ. |
| **B2** | Retrieve (BM25+vector+RRF+rerank) tune **sau** khi chunk đã chọn. |
| **B3** | Đóng CI: sau này đổi chunk lại → eval tự chạy; B1 chưa làm harness. |
| **Phase C** | Serve/secure sau B3 — không nhảy sớm. |
| **Elective query transforms** | Chỉ sau B2 nếu metric vẫn kẹt — **không** học ở B1. |
| **RAPTOR** | Elective khi câu “tổng hợp toàn năm” fail — **cấm** trong B1. |

---

## E. Production Reality

**Phổ biến:** đội RAG A/B vài chiến lược chunk trên eval set cố định; giữ config thắng trong code/config; mọi đổi splitter sau đó phải qua regression eval.

**B1 mức tối thiểu:** 3 biến thể LangChain đã nêu + Ragas (code S16/A11 sẵn) + chọn theo số.

**Trade-off:** parent-child tốn store/complexity; semantic phụ thuộc embedding cost; prefix làm chunk dài hơn. Winner = cái **số tốt hơn trên golden**, không phải cái “đúng textbook”.

---

## F. Demo vs Production

| | Session B1 (demo) | Production |
|---|---|---|
| **Build** | 3 biến thể trên corpus clinic học + bảng Ragas | Nhiều corpus, shadow eval, canary |
| **Fixture / eval** | Golden S15 + Ragas 4 metrics (tái dùng A11) | Online + offline; slice theo loại doc |
| **Cấm** | Chọn winner vì “thấy chunk đẹp”; thêm RAPTOR “cho đủ” | Một lần A/B ≠ tối ưu mãi |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có B1 | Học ở |
|---|---|
| Hybrid + rerank lệch sau đổi chunk | **B2** |
| Đổi ingest/chunk làm tụt số mà CI không chặn | **B3** |
| Câu tổng hợp toàn corpus vẫn fail | Elective **RAPTOR** (trigger) |
| Query wording lệch corpus | Elective **query transforms** (sau B2, nếu kẹt) |

**Overengineer — đừng làm ở B1:** RAPTOR/GraphRAG; tự viết splitter phức tạp thay lib; tune retrieval sâu (B2); viết CI đầy đủ (B3).

---

Đủ bức tranh → giải thích lại vì sao phải có bảng số rồi mới [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
