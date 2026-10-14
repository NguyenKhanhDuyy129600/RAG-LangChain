# D1 — LangGraph cơ bản · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Khóa: **C8** đã xong concept/stack phục vụ serve.
> Code dự kiến: module graph agent (Planner→Searcher→Writer) + MemorySaver.
> **Chưa BUILD** cho tới khi nắm overview (state / node / checkpoint).

## Mental model (kỹ thuật)

**Invariant:** Câu hỏi (+ `thread_id`) → **StateGraph** chạy lần lượt **Planner → Searcher → Writer** → mỗi bước cập nhật state → **MemorySaver** lưu checkpoint theo thread. D1 không tool booking, không interrupt.

```
state = {messages | plan | docs | answer, ...}
  → add_node("planner") / ("searcher") / ("writer")
  → add_edge tuần tự
  → compile(checkpointer=MemorySaver())
  → invoke(input, config={"configurable": {"thread_id": "..."}})
```

## Capability status (D1)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa |
| **Implemented** | Chưa |
| **Tested** | Chưa |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| Cần nhiều bước có nhớ | StateGraph + MemorySaver | Chain một phát rồi “giả vờ” multi-step |
| Planner | Ghi plan ngắn vào state | Gọi tool HIS (D3) |
| Searcher | Lấy context từ retriever đã có | Viết lại hybrid/rerank từ đầu |
| Writer | Trả lời từ plan + docs trong state | Bịa khi docs trống (siết D4) |
| Muốn multi-agent | Để elective khi trigger | CrewAI trong D1 |

Lib: **langgraph** `StateGraph`, `MemorySaver` (hoặc checkpointer tương đương trong docs hiện tại).

---

## API (lib làm; user nối)

```python
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

class AgentState(TypedDict):
    question: str
    plan: str
    docs: list
    answer: str

def planner(state: AgentState) -> dict:
    # LLM hoặc rule → {"plan": "..."}
    ...

def searcher(state: AgentState) -> dict:
    # retriever.invoke(state["question"]) → {"docs": [...]}
    ...

def writer(state: AgentState) -> dict:
    # LLM + docs → {"answer": "..."}
    ...

graph = StateGraph(AgentState)
graph.add_node("planner", planner)
graph.add_node("searcher", searcher)
graph.add_node("writer", writer)
graph.set_entry_point("planner")
graph.add_edge("planner", "searcher")
graph.add_edge("searcher", "writer")
graph.add_edge("writer", END)

app = graph.compile(checkpointer=MemorySaver())
# result = app.invoke({"question": "..."}, config={"configurable": {"thread_id": "demo-1"}})
```

- **Vào:** state tối thiểu có `question`. **Ra:** state có `answer` (+ plan/docs).
- User viết: nội dung 3 node và schema state — không đoán tên API ngoài docs LangGraph.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Graph |
|---|---|---|---|---|
| 1 | Định nghĩa `AgentState` | fields → TypedDict | Thiếu field cần dùng → sửa schema | Chưa compile |
| 2 | Viết 3 node explicit | state → partial update | Mỗi node trả đúng key | Chưa |
| 3 | Nối edge tuần tự + compile + MemorySaver | graph app | `invoke` ra `answer` | Có |
| 4 | Cùng `thread_id` gọi lại / đọc state | config thread | Checkpoint giữ được turn trước (theo API get_state) | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | Graph 3 node + MemorySaver chạy được trên câu hỏi demo. |
| **Ô vàng** | Trace được: plan → docs → answer; cùng thread còn checkpoint. |
| **Không** | Tool booking; conditional skip retrieve; interrupt; CrewAI/DSPy. |

---

## PROVE (gợi ý)

1. `invoke` một câu → có plan, docs (hoặc list rỗng có chủ đích), answer.
2. Giải thích được MemorySaver + `thread_id` khác “chat history C3” thế nào.
3. Nói được D1 chưa đặt lịch / chưa HITL — chỗ đó là D3/D5.

## Tự kiểm

1. Node và edge khác nhau chỗ nào?
2. Vì sao cần checkpointer trước khi học D5?
3. Vì sao D1 không dùng CrewAI?
