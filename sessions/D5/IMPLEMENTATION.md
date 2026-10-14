# D5 — Human-in-the-loop · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Nền: [`../D1/`](../D1/) checkpointer + [`../D3/`](../D3/) tool.
> Code dự kiến: điểm `interrupt` trước book; resume; assert tool result.
> **Chưa BUILD** cho tới khi nắm interrupt / resume / confirm.

## Mental model (kỹ thuật)

**Invariant:** Trước side-effect rủi ro → **interrupt** chờ người → chỉ khi approve mới **resume** cùng `thread_id` → tool chạy → **đọc** `tool_result`/API response để xác nhận. Reject → không gọi HIS.

```
… → (sắp book)
  → interrupt(payload=args dự kiến)
  → human: approve | reject
  → resume(thread_id)
       approve → ToolNode/book → confirm result trong state
       reject  → END / message cancelled (API không bị gọi)
```

## Capability status (D5)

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
| Book / ghi DB / gửi dữ liệu | Interrupt trước gọi API | Auto-run vì “LLM chắc rồi” |
| Câu hỏi SOP / chào | Không interrupt | Phiền bác sĩ mọi turn |
| Sau approve | Resume + chạy tool + đọc result | Coi approve = đã book |
| Reject | Không gọi API | Gọi rồi rollback “tự nghĩ” trong D5 |
| Checkpointer | Bắt buộc (MemorySaver demo ok) | Graph không checkpoint |

Lib: LangGraph `interrupt` / pattern human-in-the-loop theo docs hiện tại; `compile(checkpointer=...)`.

---

## API (lib làm; user nối)

```python
from langgraph.types import interrupt  # theo docs LangGraph đang dùng

def book_with_approval(state: dict) -> dict:
    args = state["pending_book"]
    decision = interrupt({"action": "book_appointment", "args": args})
    # decision từ resume: {"approved": True/False, ...}
    if not decision.get("approved"):
        return {"tool_result": {"ok": False, "reason": "rejected"}}
    # chỉ khi approved mới gọi tool/API C5
    result = book_appointment.invoke(args)  # hoặc call nội bộ
    return {"tool_result": result}
```

- **Vào interrupt:** payload hiển thị cho người duyệt. **Ra sau resume:** decision + (nếu có) tool_result.
- User viết: nhánh reject; chỗ **assert** `tool_result` sau approve (không hardcode success).

*Tên API `interrupt` / cách truyền resume value có thể lệch bản LangGraph — bám docs trong repo/env; invariant không đổi.*

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Graph |
|---|---|---|---|---|
| 1 | Đảm bảo compile có checkpointer | app | `thread_id` resume được | Có |
| 2 | Chèn interrupt trước book | state → paused | Lần invoke đầu dừng, API chưa gọi | Có |
| 3 | Resume reject | decision | API vẫn không gọi | Có |
| 4 | Resume approve → tool chạy | decision + API | `tool_result` từ API; Writer/state phản ánh đúng | Có |
| 5 | Confirm: sau resume đọc result | — | Approve + API fail → không claim booked | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | HITL trên 1 risky tool (book); reject/approve; confirm result. |
| **Ô vàng** | Không approve → không side-effect; approve → có bằng chứng tool chạy (hoặc lỗi API rõ). |
| **Không** | HITL mọi node; full ACL C7 UI; CrewAI. |

---

## PROVE (gợi ý)

1. Invoke tới interrupt: spy/mock chứng minh HIS chưa gọi.
2. Reject → vẫn chưa gọi.
3. Approve → gọi 1 lần; state có result thật.
4. Giải thích: D1 checkpoint liên quan resume thế nào.

## Tự kiểm

1. Vì sao chỉ risky side-effects?
2. Approve khác “đã book” chỗ nào?
3. Thiếu MemorySaver thì hỏng điều gì?
