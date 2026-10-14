# C3 — Session Memory · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md).
> Code dự kiến: bọc chain query bằng history; `/query` nhận `session_id`.
> **Invariant cứng:** session state ≠ semantic cache Redis.

## Mental model (kỹ thuật)

**Invariant:** Mỗi `session_id` có danh sách message; trước khi gọi LLM, **cắt window** rồi **inject** vào prompt/chain. Cache (nếu có) là lớp khác — không thay history.

```
session_id → get_history()
  → append HumanMessage(question)
  → messages[-window:]
  → chain / retrieve+LLM
  → append AIMessage(answer) → save
```

## Capability status (C3)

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
| Follow-up “còn…?” | Đọc history cùng session | Chỉ embed câu mới rồi cầu may |
| History dài | Cắt window N turn | Nhét infinite vào context |
| Câu trùng / tiết kiệm tiền | Semantic cache **tách** (đã có nền) | Xóa history để “cache thay” |
| Cần agent graph đầy đủ | Có thể checkpointer tối thiểu; sâu = **D1** | Nhét Planner/Writer trong C3 |

Lib (chọn **một** hướng chính):

- LangChain `RunnableWithMessageHistory`, hoặc
- LangGraph checkpointer (`MemorySaver` / tương đương) cho chat graph mỏng.

---

## API (lib-call chuẩn)

```python
# Hướng A — minh họa bề mặt API (đúng import theo version LangChain đang dùng)
from langchain_core.runnables.history import RunnableWithMessageHistory
# chain_with_history = RunnableWithMessageHistory(
#     runnable,
#     get_session_history,  # user viết: session_id → ChatMessageHistory / store
#     input_messages_key="input",
#     history_messages_key="history",
# )
# result = chain_with_history.invoke(
#     {"input": question},
#     config={"configurable": {"session_id": session_id}},
# )
```

```python
# Hướng B — LangGraph checkpointer (minh họa)
# from langgraph.checkpoint.memory import MemorySaver
# graph.compile(checkpointer=MemorySaver())
# config = {"configurable": {"thread_id": session_id}}
```

- **Vào:** question + session_id. **Ra:** answer; history dài thêm 2 message (user/ai).
- User viết: `get_session_history`, hằng số window, nối vào `/query`.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | Store history theo session_id (dict/Redis) | id → list messages | Hai session không lẫn |
| 2 | Hàm cắt window | list → list≤N | N=2 giữ đúng 2 turn gần nhất |
| 3 | Bọc chain bằng History API hoặc checkpointer | invoke + config | Turn 2 tham chiếu được turn 1 |
| 4 | Nối FastAPI `/query` + field session_id | HTTP → answer | Cùng id: follow-up ok; đổi id: không nhớ |
| 5 | (Nếu có cache) chứng minh cache hit ≠ có history | — | Giải thích được tách lớp |

---

## Deliverable

| | |
|---|---|
| **Code** | History + window + inject trên `/query`. |
| **Ô vàng** | Hội thoại 2–3 turn cùng session hiểu follow-up. |
| **Không** | Coi Redis cache = memory; full agent D1; JWT. |

---

## PROVE (gợi ý)

1. Cùng `session_id`: turn1 nêu dịch vụ/combo giả → turn2 hỏi follow-up → trả lời có ngữ cảnh.
2. Đổi `session_id` → không còn ngữ cảnh turn1.
3. Nói một câu: memory ≠ semantic cache.

## Tự kiểm

1. Window cắt gì, vì sao cần?
2. `session_id` đi vào đâu trong API?
3. Redis vừa cache vừa history được không — khi nào tách key/trách nhiệm?
