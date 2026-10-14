# D5 — Human-in-the-loop · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: Serve / agent — **bác sĩ/admin duyệt** trước ghi lịch / side-effect.
> Khóa: **C8**; [`../D1/`](../D1/) MemorySaver; tool [`../D3/`](../D3/).

## A. Big Picture

**Doanh nghiệp đang giải:** đặt lịch, gửi dữ liệu, ghi DB — nếu agent tự làm hết thì một tool_call sai (hoặc injection) có thể **đổi dữ liệu thật**. Cần **con người duyệt** đúng lúc: graph **dừng** (`interrupt`) → bác sĩ approve/reject → **resume** từ checkpoint → tool mới chạy → **xác nhận** tool đã chạy thật sau resume.

**D5 nằm đâu:** ngay **trước** side-effect (thường trước/thay lúc gọi book ở D3). D5 **không** duyệt mọi câu RAG thường. D5 **không** thay ACL [`../C7/`](../C7/). D5 **không** thay Critic text [`../D4/`](../D4/).

```
LLM muốn book
        │
        ▼
   ★ D5 interrupt (chờ bác sĩ)
        │ approve → resume → Tool chạy → xác nhận result
        │ reject  → không gọi API
```

**Nếu không có D5:** D3 auto-book + C8 retry vẫn có thể ghi nhầm; không có cửa người thật.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước D5** | D1 checkpoint; D3 gọi tool khi LLM yêu cầu (demo). |
| **Vấn đề** | Side-effect rủi ro không có cổng người. |
| **D5 thêm** | `interrupt` → approve → resume; chỉ risky actions; confirm tool sau resume. |
| **Sau D5** | HITL tối thiểu. Chưa guardrail stream đầy đủ (D6). |

```
TRƯỚC D5                 SAU D5
tool_call ──► API        tool_call ──► interrupt ──► (duyệt) ──► API ──► confirm
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải D5 |
|---|---|---|---|
| Vào | Tool args dự kiến (patient, slot, …) | Pause graph | Không chấm faithfulness (D4/A11) |
| Xử lý | Người approve/reject | Resume cùng `thread_id` | Không build UI hospital full |
| Ra | Tool result thật sau resume **hoặc** cancelled | Phải **đọc** result, không giả định | — |

**Hai mốc đừng gộp**

| Mốc | Nghĩa |
|---|---|
| Approve | Người cho phép tiếp |
| Tool result sau resume | Side-effect **đã** xảy ra (hoặc API lỗi) — phải kiểm |

---

## D. Connection Map

| Liên hệ | Vì sao dính D5 |
|---|---|
| **D1** | Không MemorySaver/checkpointer → không resume đúng state. |
| **D3** | Booking = canonical risky tool cần HITL. |
| **C5** | API HIS là nơi ghi sau khi approve. |
| **C7** | Ai được làm bác sĩ duyệt / role — HITL ≠ đủ ACL. |
| **C8** | Sau resume, retry vẫn tôn trọng idempotency D3. |
| **D4** | Abstain chữ ≠ dừng ghi DB. |
| **D6** | Injection có thể *tạo* tool_call xấu — HITL là lớp chặn cuối trước ghi. |

---

## E. Production Reality

**Phổ biến:** approval queue; timeout; audit ai approve; chỉ gate write/delete/send; read-only RAG không interrupt.

**D5 mức tối thiểu:** interrupt một risky tool + resume + confirm chạy. Đủ Pareto HITL.

**Trade-off:** interrupt nhiều → bot chậm; interrupt ít → rủi ro. Session: **chỉ risky side-effects**.

---

## F. Demo vs Production

| | Session D5 (demo) | Production |
|---|---|---|
| **Build** | `interrupt` + approve trong CLI/notebook + resume | Inbox bác sĩ, SLA, mobile approve |
| **Fixture** | 1 book cần duyệt; 1 reject không gọi API | Đa ca đồng thời, expire token |
| **Cấm** | HITL mọi “xin chào”; coi approve = tool đã chạy | Approve ≠ success API |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có D5 | Học ở |
|---|---|
| Ai được approve (JWT/ACL) | **C7** |
| Injection tạo tool độc | **D6** |
| Eval hội thoại có HITL | **D6** session eval |
| Multi-agent phân công duyệt | Elective CrewAI nếu 1 graph không đủ |

**Overengineer — đừng làm ở D5:** full hospital workflow engine; CrewAI; tự viết checkpointer DB phức tạp nếu MemorySaver đủ demo.

---

Đủ bức tranh → nhấn “approve ≠ tool đã chạy” rồi mới [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
