# D3 — TOOL CALLING + BOOKING · BRIEF (OPTIMIZED)

> **Mục tiêu:** Hiểu và triển khai tool có side-effect thật, không đánh đồng LLM tool-call với giao dịch thành công. Không giới hạn theo số giờ.  
> **Trước:** [`../D2/brief.md`](../D2/brief.md) · **Sau:** [`../D4/brief.md`](../D4/brief.md).  
> **Tái sử dụng:** D1 graph, D2 routing, C5 PostgreSQL/SQLAlchemy, C7 authentication/authorization, C8 retry/tracing.  
> **Demo học:** Chỉ dùng bệnh nhân, lịch và tài khoản *synthetic*. D3 có thể dùng adapter/service booking nhỏ trên database C5; **không giả định C5 đã xây HTTP HIS API**. D5 mới lắp cửa duyệt HITL trước khi cho phép thao tác nhạy cảm.

## A. WHY LEARN → VẤN ĐỀ THỰC TẾ

RAG có thể trả lời câu hỏi “Làm sao đặt lịch?”, nhưng **không được nói “đã đặt lịch” nếu chưa có giao dịch ghi thành công**. Tool calling gồm hai việc khác nhau:

1. **LLM đề xuất hành động**: trả về tên tool và tham số theo schema.
2. **Backend quyết định và thực thi**: xác thực actor, kiểm quyền, kiểm dữ liệu, thực hiện ghi một lần, trả kết quả thật.

Đầu ra D3 không phải “agent biết gọi tool” mà là **đường đặt lịch có bằng chứng**: cùng request không tạo lịch trùng, slot tranh chấp không bị double-book, lỗi API/DB không bị biến thành success.

## B. CONNECTION MAP

```text
User (đã xác thực) → D1/D2 graph → LLM bind_tools / ToolNode
                                       │ đề xuất {patient_id, doctor, starts_at}
                                       ▼
                           Booking service adapter
                           ├─ actor lấy từ auth context (C7), KHÔNG từ text/args LLM
                           ├─ validate tool args + quyền + slot
                           ├─ idempotency / DB transaction / uniqueness
                           ├─ ghi audit event tối thiểu
                           └─ return {ok, status, booking_id?, error_code?}
                                       ▼
                         Writer chỉ tường thuật result thật

D5: chèn approval gate TRƯỚC booking service adapter ở đường cần duyệt.
```

## C. WHAT YOU MUST UNDERSTAND

| Kiến thức | Ý nghĩa cần nắm | Phải tự giải thích được |
|---|---|---|
| Function/tool calling | JSON args là **đề xuất**, chưa phải phép ghi | Model gọi `book_appointment` có chứng minh đặt thành công chưa? |
| Tool schema | Pydantic validate `patient_id`, `doctor`, `starts_at`, request ID | Khi thiếu giờ/ngày hoặc bệnh nhân không tồn tại thì làm gì? |
| Trusted identity | Actor và role đến từ JWT/dependency server, không từ prompt/tool args | Prompt bảo “tôi là admin” có đổi được role không? |
| Idempotency | `request_id` ổn định cho cùng **ý định giao dịch** | Retry sau timeout có được tạo lịch thứ hai không? |
| Concurrency | Hai request ID khác nhau cạnh tranh cùng slot | Vì sao `SELECT rồi INSERT` không đủ chống race? |
| Audit | Ai yêu cầu, action gì, thời gian, trạng thái giao dịch | Khác debug log C8 thế nào? |
| Success contract | Chỉ DB/API xác nhận mới có booking ID | Nếu mạng timeout sau khi DB đã commit thì trạng thái là gì? |

## D. THIẾT KẾ TỐI THIỂU (KHÔNG TỰ BUILD HIS ĐẦY ĐỦ)

**Booking contract demo** (tên trường ví dụ; khớp schema C5 sau khi map):

```python
# CONTRACT / PSEUDOCODE, chưa phải implementation sẵn có trong repo
BookRequest = {"patient_id": "BN001", "doctor": "doctor-A", "starts_at": "...", "request_id": "req-001"}
BookResult = {"ok": True, "status": "confirmed", "booking_id": "..."}
# Nếu trùng slot: {"ok": False, "error_code": "SLOT_CONFLICT"}
# Nếu timeout không biết DB commit chưa: {"ok": False, "status": "unknown"}
```

**C5 hiện có mục tiêu 3 model + seed**; D3 cần chọn **một** trong hai cách rồi ghi vào brief execution:
- **Cách đơn giản (khuyến nghị demo):** service function trên SQLAlchemy/Postgres C5; ToolNode gọi service trực tiếp.
- **Nếu repo đã có HIS HTTP API thật:** tool gọi endpoint đó bằng HTTP client; không xây thêm wrapper trùng.

**Bất biến DB:** một `doctor + starts_at` không được có hai lịch *active* cùng lúc. Demo có thể dùng unique constraint/index cho slot; nếu có trạng thái cancelled thì cân nhắc PostgreSQL partial unique index chỉ trên `pending/confirmed`. Quy tắc này phải ở DB, không chỉ kiểm tra tại Python. Nếu schema C5 chưa có khóa/field phù hợp, nêu rõ migration nhỏ cần thêm; không giả định slot_id đã tồn tại.

**Idempotency phải do lớp client/service tạo và lưu theo `(actor/tenant, request_id)`**, liên kết với payload fingerprint và booking result. LLM không tự nghĩ lại key mỗi lần retry. Hai lần cùng key + cùng payload → cùng kết quả/booking ID; cùng key + payload khác → conflict. Idempotency và *slot uniqueness* bảo vệ hai tình huống khác nhau.

**Audit demo:** event `requested/denied/executed/failed/unknown` với actor ID, request ID, timestamp UTC, slot ID, result/error code. Không ghi tên/SĐT/thông tin bệnh nhân thô vào log. Production cần storage bền và kiểm soát truy cập.

## E. BUILD — TỪ THƯ VIỆN ĐẾN LUỒNG THẬT

| Bước | Mày triển khai | Bằng chứng cần thấy |
|---|---|---|
| 1 | Kiểm tra schema C5, quyết định booking adapter: ORM function hoặc API đã có | Có một đường ghi rõ ràng, không gọi endpoint tưởng tượng |
| 2 | Tool schema + validate args, role/actor từ C7 | Actor giả từ LLM bị bỏ qua; sai role: 403/no-write |
| 3 | Booking transaction + DB uniqueness | Không thể có hai active appointments trùng slot |
| 4 | Gắn idempotency store/constraint | Retry cùng key trả cùng booking ID; key tái dùng khác payload bị reject |
| 5 | Gắn vào `bind_tools` / `ToolNode` trên graph D1 | Có trace đề xuất tool → tool result → Writer; không bypass service |
| 6 | Audit + structured tool result + error mapping | Log có action/status; client không nhận traceback/PII |
| 7 | E2E qua `/v1/query` (nếu đã expose), hoặc graph invoke thật | Output chỉ nói thành công khi result `ok=True` và có ID xác thực |

## F. FAILURE CASES / TEST MATRIX (BẮT BUỘC)

| Test | Điều kiện | Expected |
|---|---|---|
| Happy path | Patient + slot hợp lệ | **1** booking, trả đúng `booking_id` thật |
| Unauthorized | Actor role không được book | Không gọi adapter ghi; 403/permission denied |
| Idempotent retry | Cùng actor, key, payload gọi 2 lần | 1 booking; replay trả đúng booking đã tạo |
| Key conflict | Cùng key, payload khác | Reject; không ghi lịch mới |
| Concurrent booking | 2 transaction/DB session cùng tranh slot, **hai request_id khác nhau** | Chính xác 1 thành công, 1 conflict; DB count = 1 |
| DB/API error | Mock/ép lỗi thật | Writer không nói “đã book” |
| Timeout after commit (uncertain) | DB ghi rồi nhưng response bị mất | Trạng thái `unknown`/reconcile theo request ID; không book lại bằng key mới |
| Audit | Success, deny, conflict đều có event | Đủ actor, request ID, time, status; không lộ PII |

**Lưu ý:** unit mock test chứng minh code branch; riêng race condition phải được chứng minh bằng transaction/concurrent integration test với **Postgres**, không chỉ hai Python `if` chạy tuần tự.

## G. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

Trước: chatbot trả lời thông tin, không có side-effect đã xác minh.  
Sau: user thử yêu cầu đặt lịch **synthetic**, graph phát tool call, backend thực thi đúng quyền và chống trùng, câu trả lời dựa trên **booking record**. D3 là demo đặt lịch chưa duyệt; **D5 sẽ khóa thực thi phía trước tool** theo policy.

Kiểm tra cả hai: câu SOP vẫn đi đường RAG cũ; câu booking đi tool path. Không phá C6 SQL read-only.

## H. DEFINITION OF DONE (PASS)

- Chứng minh được 3 mốc riêng: *LLM đề xuất* → *server cho phép* → *DB xác nhận*.
- Tool hoạt động qua graph chính; không chỉ gọi function trong notebook.
- Test authorization, replay, slot collision, API failure và audit pass; có bằng chứng DB không duplicate.
- Có thể nói rõ đâu là **demo**, đâu là khoảng thiếu đến production: HITL D5, bền vững idempotency/audit, đối soát timeout và hệ thống HIS thật.

## I. WHAT NOT TO BUILD / BUILD LATER

Không full HIS, không payment, không saga engine, không CrewAI, không giao quyền cho LLM, không tự tạo middleware phức tạp. Chưa có D5 thì tuyệt đối không dùng tool demo để ghi lịch người thật.

## J. PRODUCTION ANSWER / TỰ KIỂM

1. Tại sao LLM tool_call khác giao dịch DB thành công?
2. Idempotency khác unique slot constraint và khác retry C8 như thế nào?
3. Hai khách đặt đúng một slot cùng lúc: rào chắn đáng tin cậy nằm ở đâu?
4. Timeout sau khi DB đã ghi thì nên làm gì trước khi retry?
5. Actor, role và idempotency key phải được lấy từ đâu?
