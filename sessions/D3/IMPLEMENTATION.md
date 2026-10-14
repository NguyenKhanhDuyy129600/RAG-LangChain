# D3 — Tool Calling + Booking · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Nền: [`../D1/`](../D1/), API [`../C5/`](../C5/).
> Code dự kiến: tool `book_appointment` + graph tool node + 3 chốt safety.
> **Chưa BUILD** cho tới khi nắm ba tín hiệu thành công.

## Mental model (kỹ thuật)

**Invariant:** LLM `bind_tools` → có `tool_calls` → **role check** → gọi HIS API với **idempotency key** → **chỉ** khi response API báo success mới coi đã book. Không tin claim của LLM.

```
messages + tools
  → model.bind_tools([book_appointment])
  → ToolNode / gọi hàm book
       → if not allowed(role): reject
       → POST HIS (Idempotency-Key / client_request_id)
       → parse response → state.tool_result
  → Writer tóm tắt từ tool_result (không bịa booking_id)
```

## Capability status (D3)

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
| User muốn đặt lịch | Cho LLM gọi tool book | Writer tự nói “đã book” không gọi API |
| Role không đủ | Từ chối trước khi gọi API | Gọi rồi nhờ C7 “sau” |
| API trả lỗi / conflict | Đưa lỗi vào state; trả lời thất bại | Đổi thành success bằng prompt |
| Retry / C8 tenacity | Cùng idempotency key | Book lần 2 slot trùng |
| Cần duyệt bác sĩ | Để **D5** | Giả vờ interrupt trong D3 nếu chưa học |

Lib: LangChain `bind_tools`; LangGraph `ToolNode` (hoặc vòng tool chuẩn docs). HTTP client gọi C5.

---

## API (lib làm; user nối)

```python
from langchain_core.tools import tool

@tool
def book_appointment(
    patient_id: str,
    slot_id: str,
    client_request_id: str,
) -> dict:
    """Đặt lịch khám qua HIS. Trả về response API (dict)."""
    # 1) role check ở lớp gọi tool / dependency — không chỉ trong docstring
    # 2) gọi C5 API kèm client_request_id
    # 3) return body JSON từ API (ok/error) — không hardcode "success"
    ...

# llm_with_tools = llm.bind_tools([book_appointment])
# ToolNode([book_appointment]) trong graph
```

- **Vào tool:** id bệnh nhân, slot, request id. **Ra:** dict từ API.
- User viết: chỗ check role + chỗ đọc `response["ok"]` (hoặc status code) trước khi Writer khẳng định.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Graph |
|---|---|---|---|---|
| 1 | Tool gọi C5 (hoặc mock cùng contract) | args → API dict | Slot hợp lệ → booking id; lệch → error | Chưa |
| 2 | Role check trước gọi | role + args → allow/deny | role sai → không hit API | Có thể unit |
| 3 | Idempotency: 2 lần cùng `client_request_id` | 2 call → 1 booking | Không double-book | Unit/API |
| 4 | `bind_tools` + ToolNode trên graph | messages → tool_result trong state | Writer chỉ affirm khi API ok | Có |
| 5 | Failure mode: API fail | — | Answer không claim success | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | Tool book + graph tool path + 3 safety (role, API truth, idempotency). |
| **Ô vàng** | Book thành công chỉ khi API ok; retry không tạo 2 lịch. |
| **Không** | Full C7 ACL; D5 interrupt (trừ ghi chú gap); CrewAI. |

---

## PROVE (gợi ý)

1. Happy path: API success → state có booking id từ response.
2. LLM/tool path nhưng API fail → không khẳng định đã book.
3. Hai request cùng idempotency key → một hiệu ứng ghi.
4. Role deny → API không được gọi.

## Tự kiểm

1. Vì sao không đủ khi LLM nói “đã đặt lịch”?
2. Idempotency liên quan C8 retry thế nào?
3. D3 còn thiếu gì so với production booking (gợi ý D5/C7)?
