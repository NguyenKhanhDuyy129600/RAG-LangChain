# C3 — Session Memory

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: lớp **Serve** — hội thoại đa turn trên API.
> Trước: [`../C2/brief.md`](../C2/brief.md). Sau: [`../C4/brief.md`](../C4/brief.md).
> **State hội thoại ≠ Redis semantic cache.**

| File | Việc |
|---|---|
| [`OVERVIEW.md`](OVERVIEW.md) | Memory vs cache; window; chỗ inject context |
| [`IMPLEMENTATION.md`](IMPLEMENTATION.md) | RunnableWithMessageHistory hoặc LangGraph checkpointer; PROVE |

Gắn `session_id` vào `/query` (C1) — không đụng ACL (C7).
