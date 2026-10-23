# GAP FILL — Kỹ năng thiếu hoàn toàn trong roadmap

> Không phải session mới. Không tính vào 12 tuần core.
> Gộp vào session đang học, hoặc side-quest 1-2 giờ/tuần (buổi tối).

## Danh sách gap

| # | Gap | Gộp vào session nào | Thời gian | Deadline | Trạng thái |
|---|---|---|---|---|---|
| 1 | Python asyncio (`async def`, `asyncio.gather`) | Ngay sau **C1 (FastAPI)** — viết lại 1 endpoint dùng async | 3 giờ | Sau C1 | ⏳ |
| 2 | Structured logging (JSON log, correlation ID) | Gộp vào **C8 (Tracing)** — thêm `structlog` bên cạnh Langfuse | 2 giờ | Khi làm C8 | ⏳ |
| 3 | Dependency mgmt (`uv` hoặc `poetry`, `.env`, pydantic-settings) | **Tuần này** — chuyển `requirements.txt` hiện tại sang `uv` | 1 giờ | Trước A11 | ⏳ |
| 4 | DSA (LeetCode easy→medium) | **Side-quest buổi tối** — 30 phút/ngày, 3 ngày/tuần | 12 tuần (~100 bài) | Song song 12 tuần | ⏳ |
| 5 | Cloud cơ bản (S3, IAM, Cloud Run hoặc ECS) | Gộp vào **C2 (Docker)** — deploy demo lên Cloud Run thay vì chỉ local | 4-5 giờ | Khi làm C2 | ⏳ |
| 6 | Token counting (`tiktoken`, pricing GPT-4o/Claude) | Gộp vào **A10 (Cost Ledger)** — thêm đếm token thật | 1 giờ | Trước A11 | ⏳ |
| 7 | Streaming SSE (`StreamingResponse`) | Gộp vào **C1 (FastAPI)** — thêm endpoint `/query_stream` | 2 giờ | Khi làm C1 | ⏳ |
| 8 | API design (error format, versioning `/v1`, pagination, rate limit, idempotency) | Gộp vào **C1** — dành 1 giờ design contract trước khi code | 1 giờ | Khi làm C1 | ⏳ |

## Tổng thời gian
- Gộp vào session: ~15 giờ (rải 12 tuần = ~1.5 giờ/tuần)
- Side-quest DSA: 30 phút × 3 ngày/tuần = ~1.5 giờ/tuần
- **Tổng: ~3 giờ/tuần ngoài giờ học chính** — không vỡ timeline.

## Việc làm ngay (trước A11)
- [ ] **Gap #3** — chuyển `requirements.txt` sang `uv` (1 giờ)
- [ ] **Gap #6** — thêm đếm token vào A10 cost ledger (1 giờ)

## Khi mở chat mới
- Gửi file này + brief session đang học.
- AI sẽ nhắc nếu session đó có gap cần gộp.