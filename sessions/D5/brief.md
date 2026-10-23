# D5 — HUMAN-IN-THE-LOOP APPROVAL · BRIEF (OPTIMIZED)

> **Mục tiêu:** Thiết kế được workflow duyệt hành động có side-effect, có kiểm quyền, chống thực thi lặp và xác nhận kết quả thật. **DEEP-DIVE do tính chất failure handling**, không phải vì đếm số test hay số giờ.  
> **Trước:** [`../D4/brief.md`](../D4/brief.md) · **Sau:** [`../D6/brief.md`](../D6/brief.md).  
> **Nền:** D1 graph/checkpointer, D3 booking service + idempotency + audit, C7 JWT/role, C8 lỗi và trace. D5 **chặn trước hành động**, không phải cho LLM “tự xin phép mình”.

## A. WHY LEARN / PRODUCTION REALITY

Một LLM đề xuất book/send/update có thể nhầm bệnh nhân, lịch hoặc quyền. Con người cần nhìn thấy **đúng payload sẽ ghi**, cho phép hoặc từ chối, rồi backend mới thực thi. Vấn đề không kết thúc ở `interrupt()`: người duyệt có thể mất quyền, payload bị thay, thao tác được resume hai lần, API timeout sau khi đã ghi, hoặc phiên chờ quá hạn.

**Ba mốc độc lập:** `approval_granted` ≠ `execution_started` ≠ `booking_confirmed`. Trong production phải phân biệt được từng mốc.

## B. CONNECTION MAP

```text
D3 LLM tool proposal (chưa ghi DB)
      ↓
Validate args + actor permission (C7)
      ↓
D5 approval record {approval_id, pending_args_digest, status=pending, expires_at}
      ↓
Approval node: interrupt(payload preview: doctor, time, synthetic patient ID)
      ├─ reject/expired/unauthorized/changed args → NO EXECUTION
      └─ approve từ actor có quyền
                 ↓
           Atomic claim approval_id (pending → approved/executing, chỉ 1 winner)
                 ↓
           D3 booking adapter (same idempotency key)
                 ↓
           Tool/DB result: confirmed | failed | unknown
                 ↓
           audit + response theo trạng thái thật
```

LangGraph checkpoint giữ graph state; **approval lifecycle, timeout policy, concurrent claim và idempotency cần được triển khai ở application/DB**. `interrupt()` KHÔNG tự tạo bộ đếm 30 phút hay tự hủy chỉ vì payload có `timeout_seconds`.

## C. WHAT YOU MUST UNDERSTAND

| Kiến thức | Nắm đến đâu |
|---|---|
| `interrupt` / `Command(resume=...)` | Dừng/chạy tiếp đúng `thread_id`, biết chỗ resume và điều kiện checkpointer |
| Checkpoint vs durable storage | `MemorySaver` đủ demo 1 process; không bảo toàn pending approvals khi restart server |
| Replay semantics | Node chứa `interrupt()` có thể được chạy lại từ đầu khi resume: code trước interrupt cần side-effect-free/idempotent |
| Authorization | Approver thực phải lấy từ JWT/session backend; **không tin** `decision["approver"]` do client khai |
| Immutable approval target | Duyệt payload cụ thể kèm digest/version; args đổi → duyệt lại |
| Expiry vs auto-cancel | Check `expires_at` lúc resume; nếu cần tự hủy khi không ai resume thì phải có scheduler/job riêng |
| Concurrent resume | Hai người cùng approve → chỉ 1 claim nguyên tử; idempotent booking giúp tránh duplicate |
| Audit / uncertain result | Ghi `requested`, `approved/rejected/expired`, `execution_*`, actor, timestamp; giữ tình huống unknown để đối soát |

## D. STATE MACHINE (DEMO HỌC)

```text
PENDING ──authorized approve──► APPROVED ──claim──► EXECUTING
   │                                  │                  ├──► CONFIRMED
   ├──authorized reject──► REJECTED   │                  ├──► FAILED
   ├──expiry check/job───► EXPIRED    │                  └──► UNKNOWN (response lost)
   └──payload changed────► NEEDS_REVIEW_AGAIN

TERMINAL: REJECTED / EXPIRED / CONFIRMED / FAILED
UNKNOWN: cần reconciliation theo idempotency key, KHÔNG tự động book bằng key mới.
```

State dùng ký hiệu minh họa; demo có thể rút gọn nhưng **không** được gộp approve với confirmed.

## E. MINIMUM CODE TO UNDERSTAND (PSEUDOCODE)

```python
from langgraph.types import interrupt, Command

# Approval node KHÔNG ghi DB trước interrupt nếu bước ghi không idempotent.
def review_node(state):
    review = {"approval_id": state["approval_id"], "preview": state["public_preview"]}
    decision = interrupt(review)
    return {"review_decision": decision}  # dữ liệu chưa đáng tin; service phải check actor/payload/expiry

# Server nhận approve: actor = get_current_user(jwt), KHÔNG lấy actor từ JSON body
# check approval belongs to tenant/thread + actor allowed + not expired + digest matches
# atomic UPDATE ... WHERE approval_id=? AND status='pending' RETURNING ...
# then: app.invoke(Command(resume={"approved": True, "approval_id": ...}), config={"configurable":{"thread_id":...}})
# execution node riêng: gọi D3 booking adapter với idempotency key được lưu bền
```

**Quan trọng:** Workflow có thể tổ chức kiểm quyền/claim atomic trong approval service ở ngoài graph; graph chỉ tiếp nhận quyết định đã được backend xác minh. Đừng dựa vào việc LLM tự trả `approved=True`. Đừng ghi audit không idempotent bên trên `interrupt()` vì resume có thể lặp lại node.

## F. BUILD — TỪ D3 SANG D5

| Bước | Mày triển khai | Bằng chứng |
|---|---|---|
| 1 | Graph D1 checkpointer + `interrupt` trước D3 booking | Pending thì booking adapter spy = 0 |
| 2 | Approval record: ID, trusted actor/tenant, arguments digest, trạng thái, expiry | Đúng một pending record / request; không lộ PII ở preview/log |
| 3 | Backend approval dependency lấy approver từ C7, check ownership/role | Role không đủ và wrong tenant bị chặn trước resume |
| 4 | Reject + approve qua `Command(resume=...)` đúng `thread_id` | Reject không write; approve mới đi tiếp |
| 5 | Chuyển execution thành node riêng + dùng D3 idempotency | Re-run/resume trùng vẫn chỉ 1 booking |
| 6 | Thêm expiry policy với clock injection/mock | Quá hạn không gọi API. Nếu cần auto-expire không cần request, implement scheduler/job riêng |
| 7 | Audit per transition + xác nhận result thực | Trace phân biệt approve / booking success / failure / unknown |
| 8 | E2E trên graph + endpoint phù hợp | Request → pending → approval → confirm/deny, giữ nguyên JWT/ACL |

## G. TEST MATRIX (ÍT NHẤT CÁC NHÁNH RỦI RO NÀY)

| Case | Expected |
|---|---|
| Approve + booking success | 1 DB booking, state confirmed, audit có actor thật và booking ID |
| Reject | 0 tool writes, state rejected |
| Approve rồi adapter/API 500 | State failed/unknown tùy loại lỗi; **không** nói “đã book” |
| Hai approve cùng approval_id | Atomic claim chỉ 1 thắng; DB idempotency chứng minh chỉ 1 hiệu ứng |
| Quá `expires_at` rồi resume | Expired, 0 tool writes (fake clock; không sleep thật) |
| Wrong `thread_id` hoặc wrong tenant | Không chạm pending state của người khác, 403/404 theo policy |
| User không có role approve | Reject trước `Command(resume=...)` |
| Args thay giữa preview và execution | Digest mismatch → yêu cầu duyệt lại; 0 writes |
| Lặp resume / process restart | Không double-book; nêu giới hạn của MemorySaver demo |
| Timeout sau DB commit, response mất | Không retry bằng key mới; reconciliation `request_id`, status unknown trước khi xác nhận |

**Tối thiểu test thật:** race/atomic claim và booking uniqueness cần Postgres; các nhánh khác có thể mock dependency và fake time để test quyết định. Không tuyên bố “concurrent safe” chỉ từ gọi graph 2 lần nối tiếp.

## H. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

Trước D5: D3 demo có thể ghi lịch khi user yêu cầu.  
Sau D5: mọi booking thuộc loại cần duyệt chỉ có thể ghi **sau một quyết định hợp lệ, còn hiệu lực, đúng payload**. UI/API có trạng thái `pending_review`, `rejected`, `expired`, `confirmed`, `failed/unknown`. Trace/audit nối được request → approval → execution.

Đường `/v1/query` hỏi SOP không phải đi qua duyệt; phân quyền C7 và tool contract D3 vẫn giữ nguyên.

## I. DEFINITION OF DONE

- Chạy đúng đường approve/reject/timeout/wrong-thread/unauthorized/concurrent/changed-args/API-fail; mỗi test có assert side-effect count.
- `interrupt` nằm trước side-effect, không có non-idempotent code chạy lại ngoài ý muốn.
- Actor/role/tenant lấy từ backend, không lấy từ JSON của LLM hoặc của người gửi resume.
- Có trạng thái `unknown` cho trường hợp khó xác định DB đã commit chưa; không giả định network timeout = chưa booking.
- Phân biệt demo `MemorySaver` và persistence cần thiết nếu triển khai multi-process.

## J. WHAT NOT TO BUILD / BUILD LATER

Không full hospital approval inbox, không scheduler phân tán nếu demo chỉ cần expiry-at-resume, không email approval nhiều tầng, không custom workflow engine/CrewAI. Không sử dụng pending approval thật với dữ liệu bệnh nhân thật khi mới có demo memory và auth.

## K. PRODUCTION ANSWER / TỰ KIỂM

1. Vì sao thêm `timeout_seconds` vào payload `interrupt` không tự động cancel?
2. D5 cần bảo vệ hai sự kiện nào riêng: **approve lặp** và **booking lặp**?
3. Vì sao không được tin `approver` trong dữ liệu `Command(resume=...)`?
4. Thay args giữa preview và lúc ghi thì xử lý thế nào?
5. Nếu process chết khi đang pending, `MemorySaver` mất gì và nên dùng gì?
6. Nếu API timeout sau khi ghi DB, tại sao không tự retry bằng request ID mới?
