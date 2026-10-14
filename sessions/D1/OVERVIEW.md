# D1 — LangGraph cơ bản · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: ô **Serve / agent** trên `roadmap_docs/SYSTEM_MAP.md` (Phase D).
> Khóa: xong **C8** (resilience + tracing) rồi mới BUILD D1.

## A. Big Picture

**Doanh nghiệp đang giải:** bot phòng khám không chỉ “retrieve rồi trả lời một phát”. Thực tế cần **nhiều bước có trạng thái**: lên kế hoạch → tìm bằng chứng → viết câu trả lời; và khi user hỏi tiếp thì **nhớ** đã làm gì (không chạy lại từ đầu mù quáng).

**D1 nằm đâu:** sau API/serve (C1+), memory hội thoại (C3), router/SQL nếu có (C6), ACL (C7), resilience (C8). D1 **không** đặt lịch HIS ([`../D3/`](../D3/)), không interrupt bác sĩ ([`../D5/`](../D5/)), không multi-agent CrewAI (elective).

```
User question (+ thread_id)
        │
        ▼
   ★ D1 StateGraph:
        Planner → Searcher → Writer
        + MemorySaver (checkpoint theo thread)
        │
        ▼
   Câu trả lời + state đã lưu
```

**Nếu không có D1:** mỗi lần gọi là chuỗi LCEL thẳng; khó pause/resume, khó chèn node (routing D2, tool D3, critic D4, HITL D5) vào đúng chỗ.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước D1** | Pipeline RAG / API có thể chạy tuần tự; C3 có history; C8 có retry/trace. Chưa graph agent chuẩn LangGraph. |
| **Vấn đề** | Nhiều bước + cần checkpoint = không còn “một Runnable chain” là đủ để mở rộng an toàn. |
| **D1 thêm** | `StateGraph` + node/edge + `MemorySaver`; ba node Planner→Searcher→Writer. |
| **Sau D1** | Có xương sống agent. Chưa skip retrieval (D2), chưa tool booking (D3), chưa critic (D4). |

```
TRƯỚC                         SAU D1
query ──► retrieve ──► answer   query ──► [Planner→Searcher→Writer]
                                         + checkpoint theo thread
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải D1 |
|---|---|---|---|
| Vào | Câu hỏi + `thread_id` (config) | — | Không JWT/ACL sâu (C7); không HIS book (D3) |
| Xử lý | State dict/TypedDict | Planner lập kế hoạch → Searcher lấy context → Writer soạn trả lời | Không CrewAI; không DSPy |
| Ra | Answer + state đã checkpoint | Có thể `invoke` / `stream` | Không coi “graph chạy được” = production-ready |

**Ba ý đừng gộp**

| Ý | Nghĩa |
|---|---|
| Node chạy | Hàm đó trả state update |
| Edge nối | Thứ tự / điều kiện đi tiếp |
| Checkpoint | State theo `thread_id` — nền cho resume D5 |

---

## D. Connection Map

| Liên hệ | Vì sao dính D1 |
|---|---|
| **C3** | History hội thoại ≠ MemorySaver graph; D1 checkpoint là state bước agent. |
| **C6** | Router vector vs SQL — sau này có thể là node; D1 chưa bắt buộc Text-to-SQL. |
| **C7** | ACL vẫn bọc trước/sau serve; graph không thay JWT. |
| **C8** | Trace/retry bọc call LLM/tool; D1 thêm cấu trúc bước. |
| **D2** | Node “cần retrieve?” gắn trên xương D1. |
| **D3–D5** | Tool / critic / interrupt — cùng graph, session sau. |
| **A11** | Faithfulness đo câu trả lời — Writer vẫn phải bám evidence (siết ở D4). |

---

## E. Production Reality

**Phổ biến:** LangGraph (hoặc tương đương) cho multi-step agent có checkpointer; thread_id = session user; observability gắn mỗi node.

**D1 mức tối thiểu:** 3 node cố định + MemorySaver. Đủ Pareto “hiểu graph trước khi thêm side-effect”.

**Trade-off:** graph cứng 3 node dễ học; production hay thêm conditional edge sớm — đó là **D2**, không nhồi vào D1.

---

## F. Demo vs Production

| | Session D1 (demo) | Production |
|---|---|---|
| **Build** | StateGraph 3 node + MemorySaver local | Checkpointer Postgres/Redis, schema state versioned |
| **Fixture** | Vài câu hỏi clinic + corpus đã ingest | Đa turn thật, timeout, partial failure từng node |
| **Cấm** | Coi demo MemorySaver = đủ HA; nhảy CrewAI vì “cool” | 1 graph đủ thì không multi-agent (xem elective) |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có D1 | Học ở |
|---|---|
| Bypass retrieval khi không cần | **D2** |
| Gọi HIS đặt lịch + an toàn tool | **D3** (+ API **C5**) |
| Self-check / abstain | **D4** |
| Bác sĩ duyệt trước side-effect | **D5** |
| Guardrail stream + eval session | **D6** |
| 1 graph không đủ điều phối nhiều agent | Elective **CrewAI** (không mở trong D1) |

**Overengineer — đừng làm ở D1:** CrewAI, DSPy, swarm multi-agent, tự viết orchestrator thay StateGraph.

---

Đủ bức tranh → giải thích lại Planner→Searcher→Writer + vì sao cần checkpoint rồi mới [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
