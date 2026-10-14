# D3 — Tool Calling + Booking · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: Serve / agent — nhánh **side-effect** đặt lịch qua HIS.
> Khóa: **C8**; Postgres/API HIS từ [`../C5/`](../C5/); xương [`../D1/`](../D1/).

## A. Big Picture

**Doanh nghiệp đang giải:** bệnh nhân/nhân viên nhờ bot **đặt lịch**. Bot chỉ “nói đã book” mà không gọi hệ thống = nguy hiểm. Cần **function calling**: LLM chọn tool → hệ thống gọi API HIS thật → đọc **response API** mới kết luận thành công.

**D3 nằm đâu:** trên graph D1 (+ có thể sau route D2). Dùng API/schema từ C5. D3 **không** làm deep ACL JWT filter 2 vòng — [`../C7/`](../C7/). D3 **không** interrupt bác sĩ — [`../D5/`](../D5/) (nhưng side-effect rủi ro sẽ cần D5).

```
User: "Đặt lịch khám da liễu 15h mai"
        │
        ▼
   LLM bind_tools → tool_calls
        │
        ▼
   ★ D3 ToolNode / gọi HIS API (C5)
        │ role ok? idempotency key?
        ▼
   Kết quả = body/status API — không phải lời LLM
```

**Nếu không có D3:** agent chỉ RAG text; không đóng được vòng “đặt lịch”. Hoặc gọi API lung tung không kiểm quyền / double-book.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước D3** | D1/D2 trả lời từ docs; C5 có schema/API lịch; C6 có thể SQL đọc. Chưa agent **ghi** lịch qua tool. |
| **Vấn đề** | Side-effect cần contract rõ: quyền, thành công thật, không book 2 lần khi retry. |
| **D3 thêm** | `bind_tools` + `ToolNode` (hoặc tương đương); tool đặt lịch gọi HIS; safety tối thiểu. |
| **Sau D3** | Book được trên demo. Chưa HITL bắt buộc (D5); chưa guardrail injection (D6). |

```
TRƯỚC                         SAU D3
… → Writer (chỉ chữ)          … → LLM+tools → HIS API → Writer (kèm kết quả tool)
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải D3 |
|---|---|---|---|
| Vào | Intent đặt lịch + slot/patient id (demo) | — | Không redact PII pipeline (C7) |
| Xử lý | LLM chọn tool → **glue kiểm role** → gọi API → đọc response | Idempotency key tối thiểu | Không tin “LLM nói ok” |
| Ra | State có `tool_result` / booking id từ API | — | Không CrewAI |

**Ba tín hiệu thành công — đừng gộp**

| Tín hiệu | Nghĩa |
|---|---|
| LLM phát tool_call | Model *muốn* book |
| Role check pass | Caller được phép gọi tool |
| API response success | HIS *đã* book (hoặc trả lỗi rõ) |

---

## D. Connection Map

| Liên hệ | Vì sao dính D3 |
|---|---|
| **C5** | Schema + API bệnh nhân/lịch — nguồn sự thật khi ghi. |
| **C6** | Đọc/tra cứu SQL ≠ ghi lịch qua tool; có thể bổ trợ “slot trống” nhưng booking = D3. |
| **C7** | Role/JWT production; D3 chỉ **minimal** role check concept + glue. |
| **C8** | Retry + circuit: **phải** có idempotency kẻo double-book. |
| **D1** | ToolNode gắn graph. |
| **D2** | Câu booking có thể bypass SOP retrieve. |
| **D5** | Approve trước side-effect rủi ro — khóa an toàn production. |
| **D4** | Critic cho câu trả lời text; không thay kiểm response API. |

---

## E. Production Reality

**Phổ biến:** tools có schema chặt; authZ trước side-effect; idempotency-key trên write; audit log; HITL với hành động nhạy cảm.

**D3 mức tối thiểu:** 1 tool book + 3 ý safety (role, API=source of truth, idempotency). Đủ Pareto agent booking.

**Trade-off:** auto-book nhanh vs an toàn — production thường D5 trước ghi; demo D3 chứng minh tool + safety tối thiểu, ghi rõ gap HITL.

---

## F. Demo vs Production

| | Session D3 (demo) | Production |
|---|---|---|
| **Build** | bind_tools + ToolNode + mock/real C5 API | Full authZ, audit, saga/compensate |
| **Fixture** | 1 patient + 1 slot; request id cố định để test idempotency | Peak giờ, conflict slot, partial failure |
| **Cấm** | Coi LLM “đã đặt” = success; bỏ role check | Tool success ≠ đã qua HITL/ACL đủ |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có D3 | Học ở |
|---|---|
| Bác sĩ/admin approve trước ghi | **D5** |
| ACL/JWT sâu, filter metadata | **C7** |
| Injection qua nội dung tool/doc | **D6** |
| Critic câu trả lời RAG | **D4** |

**Overengineer — đừng làm ở D3:** CrewAI; tự viết agent loop thay ToolNode; payment gateway; full BPMN.

---

Đủ bức tranh → nhắc lại “API response ≠ lời LLM” rồi mới [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
