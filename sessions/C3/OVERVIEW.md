# C3 — Session Memory · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: **Session state**. Trước: [`../C2/brief.md`](../C2/brief.md). Sau: [`../C4/brief.md`](../C4/brief.md).

## A. Big Picture

**Doanh nghiệp đang giải:** khách hỏi “còn combo không?” — bot phải nhớ **combo đang nói** trong phiên, không chỉ retrieve SOP lạnh. Đó là **session memory** (lịch sử hội thoại), không phải cache câu trả lời giống nhau.

**C3 nằm đâu:** sau API (+ ideally compose C2). **Trước** versioning (C4). Không thay retrieve; **bổ sung** lịch sử vào prompt.

```
User turn N
   + history (window)
        │
        ▼
   ★ C3: gắn message history theo session_id
        │
        ▼
   retrieve + LLM (như C1) — có context “đang nói gì”
```

**Nếu không có C3:** mỗi request độc lập → follow-up vỡ.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C3** | `/query` một shot. Redis (nếu có) có thể dùng **semantic cache** câu hỏi→đáp án. |
| **Vấn đề** | Nhầm cache với memory: cache trả lời cũ; memory giữ **chuỗi thoại** để hiểu đại từ / “còn…”. |
| **C3 thêm** | History theo `session_id` + **window** (cắt N turn) + inject vào chain. |
| **Sau C3** | Follow-up trong phiên ổn hơn. Chưa agent tool (D3). Chưa HITL (D5). |

```
TRƯỚC                              SAU C3
câu → retrieve → LLM               câu + history_window → retrieve/LLM
(cache riêng nếu hit)              state ≠ cache
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C3 |
|---|---|---|---|
| Vào | `question` + `session_id` | Load history | Không JWT ACL |
| Xử lý | Append user/ai; cắt window; inject | — | Không semantic cache = memory |
| Ra | Answer; history cập nhật | — | Không checkpointer agent phức tạp bắt buộc (có thể chọn LangGraph tối thiểu) |

**Hai khái niệm — đừng gộp**

| | Việc | Lưu gì |
|---|---|---|
| **Session memory** | Hiểu hội thoại | Message list theo session |
| **Semantic cache** | Tiết kiệm gọi LLM khi câu gần giống | Embedding câu → đáp án cũ |

---

## D. Connection Map

| Liên hệ | Vì sao dính C3 |
|---|---|
| **C1** | Endpoint nhận `session_id`. |
| **C2** | Redis có thể backend store history **hoặc** vẫn cache — tách trách nhiệm trong code. |
| **D1** | Checkpointer LangGraph sâu hơn; C3 đủ window cho RAG chat. |
| **C6** | Router vẫn theo câu (+ có thể nhìn history) — không gộp bài. |

---

## E. Production Reality

**Phổ biến:** window / summarize cũ; TTL session; store Redis/DB; tách cache layer.

**C3 mức tối thiểu:** history + window + inject. Một trong hai API: `RunnableWithMessageHistory` **hoặc** checkpointer LangGraph mỏng.

**Trade-off:** window ngắn → quên; dài → tốn token. Chọn N có chủ đích trên demo.

---

## F. Demo vs Production

| | Session C3 (demo) | Production |
|---|---|---|
| **Build** | Window cố định + session_id | Summarization, PII trong history, TTL, multi-device |
| **Store** | Memory in-proc hoặc Redis đơn giản | Store bền + GDPR delete |
| **Cấm** | Gọi Redis cache là “đã có memory” | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C3 | Học ở |
|---|---|
| Agent đa bước + interrupt | **D1 / D5** |
| Redact PII trong log/history | **C7** |
| Trace theo session | **C8** / D6 |

**Overengineer — đừng làm ở C3:** long-term user profile; vector memory cá nhân; multi-agent.

---

Đủ bức tranh → giải thích **memory ≠ cache** rồi [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
