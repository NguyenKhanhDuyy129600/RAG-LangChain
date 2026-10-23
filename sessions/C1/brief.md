# C1 — FASTAPI SERVICE · BRIEF (REVISED)

> **Mức học: BUILD + UNDERSTAND.** Không dùng số giờ để đánh giá hoàn thành.
> Trước: `../B3/brief.md` · Sau: `../C2/brief.md`.
> Tái sử dụng pipeline RAG/ingestion hiện có; không viết lại retrieval hay parser.
> **Đích sản phẩm:** RAG Clinic có HTTP API chạy local, được kiểm thử, frontend/n8n có thể gọi. Chưa triển khai JWT/ACL (C7), Docker (C2), memory (C3).

## 1. WHY LEARN — Vì sao cần C1?

CLI chỉ phục vụ developer. Hệ thống doanh nghiệp cần giao diện truy cập ổn định: ứng dụng gửi câu hỏi, nhận câu trả lời; gửi tài liệu, nhận trạng thái; khi lỗi nhận thông báo có cấu trúc thay vì traceback. FastAPI là lớp **serve**, không phải một RAG thứ hai.

**Kết nối:** A0–A10 cung cấp ingest; A11–B3 giữ chất lượng; `src/main.py`/`src/pipeline` đang có retrieval + generation. C1 trích logic khỏi vòng `input()` và bọc thành các hàm được gọi qua HTTP.

```text
HTTP request → Pydantic validate → API handler → existing RAG/ingest service
                                                → response model / error contract
                                   ↑
                           tests + basic logs
```

## 2. SAU BUỔI NÀY MÀY HỌC ĐƯỢC GÌ?

1. **HTTP/API nền tảng:** GET vs POST, request body, JSON response, mã 200/202/400/404/422/500/503/504; ý nghĩa `/v1` và OpenAPI `/docs`.
2. **FastAPI + Pydantic:** định nghĩa input/output schema, reject dữ liệu không hợp lệ, dependency injection cơ bản để test được mà không gọi LLM thật.
3. **Service boundary:** phân biệt router (HTTP) với business logic (RAG, ingest); tái sử dụng `ask`, retriever và dispatcher thay vì copy code.
4. **Sync vs async thực chất:** `def` endpoint được FastAPI xử lý khác `async def`; `await` dành cho I/O bất đồng bộ; OCR/Docling CPU-bound không nhanh lên chỉ nhờ `asyncio.gather`.
5. **Streaming SSE căn bản:** event stream, `text/event-stream`, cách phía client nhận từng phần; API có streaming chỉ khi pipeline bên dưới thực sự stream.
6. **Error/timeout:** các lỗi validation, upstream timeout, unavailable, unexpected; không trả secret/stack trace; hiểu timeout phải cấu hình ở đúng client/LLM call.
7. **API testing:** dùng `TestClient`/dependency override để test mà không trả tiền LLM; biết kiểm tra response shape và status code.
8. **Ingest endpoint safety:** không nhận đường dẫn bất kỳ từ client để mở file hệ thống; trong demo chỉ nhận `document_id` trong thư mục whitelist hoặc upload đã kiểm soát.

## 3. PHẠM VI BUILD CỐT LÕI

| Endpoint | Input → Output | Điều phải chứng minh |
|---|---|---|
| `GET /health` | — → trạng thái tiến trình API | 200 ngay cả khi không cần gọi LLM; phân biệt liveness với readiness |
| `POST /v1/query` | `question` → `answer`, `sources`, `request_id` | Trả lời được 1 câu SOP trên index hiện có |
| `POST /v1/ingest` | `document_id` được cho phép → `status`, `accepted/skipped`, `reason` | Gọi **ingestion A** thật, phản hồi lỗi rõ; không giả vờ đã index xong khi chưa xong |
| `POST /v1/query_stream` | `question` → SSE events | Nhận token/chunk nhiều lần + kết thúc rõ; có phương án xử lý lỗi trước/sau khi mở stream |

`query_stream` **là phần thực hành mở rộng trong C1**, nhưng vẫn phải hiểu nguyên tắc streaming; nếu generator cũ chỉ tạo answer cuối cùng, trước hết nối `/v1/query` thật rồi mới đổi sang API stream của model. Không chia chuỗi answer có sẵn thành từng chữ để giả streaming.

**Ví dụ hợp đồng lỗi:**

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid question",
    "details": {"field": "question"}
  },
  "request_id": "demo-123"
}
```

Không nhất thiết ép mọi lỗi thành 500. Lỗi sau khi SSE đã gửi headers thì không thể đổi HTTP status như response thường; gửi event lỗi và đóng stream.

## 4. THỨ TỰ HỌC/BUILD (KHÔNG GẮN THỜI GIAN)

1. **Tách service:** tạo hàm `query_service(question)` gọi lại code S0–S16/B2; xoá phụ thuộc vào `input()` trong luồng API; tái sử dụng singleton/client khi phù hợp.
2. **Khởi động:** `FastAPI`, `/health`, `/docs`; hiểu request đi qua route nào.
3. **Model:** `QueryRequest`, `QueryResponse`, `IngestRequest`, `IngestResponse`; validate question không rỗng; metadata/sources có schema rõ.
4. **`/v1/query`:** nối index hiện tại; nếu store thiếu, trả lỗi có kiểm soát, không tự báo thành công.
5. **`/v1/ingest`:** giới hạn nguồn ingest, gọi dispatcher + bước ghi store thực; nếu hiện pipeline A10 chưa nối store, ghi là **integration blocker**, không stub rồi đánh dấu complete.
6. **Error + config:** exception handler cho lỗi dự đoán; request ID; config timeout ở model/client; log exception nội bộ nhưng response không chứa secret.
7. **Test:** happy path, validation, missing/unavailable store, ingestion reject path/ID không hợp lệ; dùng fake service cho test nhanh.
8. **Streaming:** gắn `StreamingResponse(..., media_type="text/event-stream")` vào nguồn token stream thật; test media type, events và termination.
9. **Async demonstration có điều kiện:** nếu SDK cung cấp async LLM call, test `await`/concurrency giới hạn; **không đặt điều kiện tốc độ cứng** kiểu 3 request phải nhanh hơn X lần, vì phụ thuộc upstream/rate limit. Batch API là **BUILD LATER** nếu chưa có use case batch query.

## 5. FAILURE MODES MÀY PHẢI XỬ LÝ

- Request thiếu field → 422 với cấu trúc lỗi có kiểm soát.
- Store chưa có → 503 hoặc lỗi hạ tầng phù hợp, không 200 với answer giả.
- Upstream LLM timeout → trả lỗi timeout có phân loại; phân biệt timeout với cancellation.
- `/ingest` nhận đường dẫn `../...` → từ chối, không đọc file ngoài vùng cho phép.
- Client ngắt giữa stream → đóng/cancel nguồn streaming nếu có thể; không để job rò rỉ.
- `async def` gọi hàm OCR/blocking sync trực tiếp → có thể khóa event loop; biết cần chuyển sang thread/process/worker thích hợp.

## 6. TEST/PROVE — Definition of Done

- [ ] HTTP `/v1/query` gọi pipeline RAG **hiện tại** và trả lời cùng nội dung với CLI cho fixture cố định (sai khác sampling nếu có được ghi nhận).
- [ ] `/v1/ingest` thật sự đưa ít nhất một file hợp lệ vào luồng ingestion → store, hoặc được đánh dấu blocker và **chưa pass**.
- [ ] Schema + error format được test: valid / invalid / unavailable / rejected input.
- [ ] SSE test cho thấy nhận nhiều events từ source stream thật; nếu chưa có SDK stream, ghi chưa hoàn thành phần này.
- [ ] Timeout được cấu hình và test bằng fake upstream (không cần chờ LLM thật).
- [ ] Một người khác có thể khởi động API và gọi 1 request dựa trên README.
- [ ] Có `request_id`/log cơ bản để tra request lỗi (structured logging sâu hơn ở C8).

## 7. INTEGRATION CHECKPOINT — RAG CLINIC ĐƯỢC THÊM GÌ?

**Trước C1:** CLI gọi RAG. **Sau C1:** RAG hiện có phục vụ qua HTTP với contract rõ, tự test được. Lưu đường dẫn API code, request/response mẫu, log lỗi và lệnh test; không được pass chỉ vì `/health` trả 200.

## 8. WHAT NOT TO BUILD / BUILD LATER

- **C2:** container, network, server Chroma.
- **C3:** session history/follow-up.
- **C4:** incremental re-ingestion và queue/job dài.
- **C7:** JWT/ACL trước khi public; C1 local demo **không public endpoint ingest vô danh**.
- **C8:** full observability.
- Không thêm WebSocket, API gateway, rate limit phức tạp, async batch endpoint chỉ để đủ danh sách.

## 9. PHỎNG VẤN — GIẢI THÍCH ĐƯỢC

1. Vì sao FastAPI endpoint không nên chứa cả thuật toán retrieval?
2. Khi nào dùng `def` và khi nào `async def`? OCR CPU-bound khác HTTP LLM I/O-bound ra sao?
3. SSE khác trả JSON một lần như thế nào, và cần gì từ SDK model?
4. Làm sao test FastAPI mà không gọi API tính phí?
5. Hệ thống phản hồi thế nào khi vector store không có hoặc client đưa path lạ?
