# D2 — Adaptive Routing · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: Serve / agent — nhánh **skip Searcher** khi không cần retrieve.
> Khóa: **C8**; xương graph từ [`../D1/`](../D1/).

## A. Big Picture

**Doanh nghiệp đang giải:** không phải câu nào cũng cần lục SOP/vector. “Xin chào”, “cảm ơn”, hoặc câu đã có trong state — vẫn retrieve = **tốn token + latency**, đôi khi nhiễu câu trả lời.

**D2 nằm đâu:** trên graph D1, trước (hoặc thay) Searcher. D2 **không** quyết vector vs Text-to-SQL — đó là [`../C6/`](../C6/). D2 **không** gọi HIS — [`../D3/`](../D3/).

```
Planner (hoặc route node)
        │
        ▼
   ★ D2: câu này cần retrieval?
        │ có  → Searcher → Writer
        │ không → Writer (bypass)
```

**Nếu không có D2:** mọi turn đều Searcher → cost cao, chậm, dễ “vơ” chunk không liên quan vào chào hỏi.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước D2** | D1: Planner→Searcher→Writer luôn đi Searcher. |
| **Vấn đề** | Retrieval là mặc định đắt; nhiều câu không cần evidence kho. |
| **D2 thêm** | Quyết định “cần retrieve?” → conditional edge skip Searcher. |
| **Sau D2** | Tiết kiệm được bypass. Chưa tool (D3), chưa critic bằng chứng (D4). |

```
TRƯỚC D2                    SAU D2
… → Searcher → Writer       … → route ──► Searcher → Writer
                                    └──► Writer (skip)
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải D2 |
|---|---|---|---|
| Vào | Câu hỏi (+ có thể plan/state) | — | Không schema SQL (C6) |
| Xử lý | Rule và/hoặc LLM nhỏ phân loại | `need_retrieval: bool` | Không fine-tune DSPy |
| Ra | Nhánh graph: có/không Searcher | — | Không đổi ACL (C7) |

**Đừng gộp hai router**

| Router | Câu hỏi | Session |
|---|---|---|
| Adaptive (D2) | Có cần **lấy document** không? | **D2** |
| Semantic serve (C6) | Trả lời bằng **vector** hay **SQL/HIS lookup**? | **C6** |

---

## D. Connection Map

| Liên hệ | Vì sao dính D2 |
|---|---|
| **D1** | Conditional edge gắn trên StateGraph. |
| **C6** | Khác tầng: C6 = nguồn dữ liệu (vector/SQL); D2 = có retrieve docs hay không. |
| **D3** | Câu “đặt lịch” có thể skip SOP retrieve nhưng vẫn cần tool — không xử lý booking ở D2. |
| **D4** | Skip retrieve rồi bịa = lỗi; critic/abstain bắt sau. |
| **C8** | Đo latency/cost trước-sau bypass trên Langfuse. |
| **A11** | Bypass đúng không làm tụt faithfulness trên câu *cần* evidence. |

---

## E. Production Reality

**Phổ biến:** intent/route node rẻ trước retriever; hoặc heuristic + LLM classifier; metrics: % bypass, cost/token, chất lượng trên tập cần-retrieve.

**D2 mức tối thiểu:** một quyết định boolean + 2 nhánh. Đủ Pareto “đừng retrieve mọi câu”.

**Trade-off:** bypass aggressive → trả lời thiếu evidence; bypass ít → không tiết kiệm. Demo chọn fixture rõ (chào vs hỏi SOP).

---

## F. Demo vs Production

| | Session D2 (demo) | Production |
|---|---|---|
| **Build** | Node/edge skip Searcher khi không cần | Threshold theo eval, A/B cost |
| **Fixture** | 1 câu chào / cảm ơn; 1 câu hỏi SOP cần docs | Log production, đa ngôn ngữ |
| **Cấm** | Coi D2 = C6 Text-to-SQL; train classifier lớn | Bypass ≠ đã an toàn hallucination |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có D2 | Học ở |
|---|---|
| Đặt lịch / side-effect | **D3** |
| Kiểm câu trả lời có được support | **D4** |
| Vector vs SQL | **C6** (nếu chưa) |
| Eval có bypass có hại faithfulness không | **A11** / **D6** |

**Overengineer — đừng làm ở D2:** DSPy optimize router; multi-label taxonomy 20 intent; CrewAI.

---

Đủ bức tranh → nói được D2 ≠ C6 rồi mới [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
