# C1 — FastAPI service · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: lớp **Serve / API**. Khóa sau B3. Trước: [`../B3/brief.md`](../B3/brief.md). Sau: [`../C2/brief.md`](../C2/brief.md).

## A. Big Picture

**Doanh nghiệp đang giải:** bot RAG chạy bằng CLI / notebook thì chỉ máy dev dùng được. Phòng khám cần **HTTP**: frontend, n8n, app khác gọi `/query` và `/ingest` như service thật.

**C1 nằm đâu:** sau pipeline ingest + retrieve + eval (A/B, B3). **Trước** Docker compose (C2), auth/JWT (C7), memory phiên (C3).

```
CLI / script (query, ingest)
        │
        ▼
   ★ C1: FastAPI ──► POST /query , POST /ingest
        │
        └── uvicorn local — chưa container (C2), chưa Bearer (C7)
```

**Nếu không có C1:** mọi thứ còn “chạy tay trên máy học” — không có contract API để demo / gắn UI.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C1** | Pipeline Python: ingest → store → retrieve → trả lời. Eval B3 có. Gọi chủ yếu script/`__main__`. |
| **Vấn đề** | Không có biên HTTP ổn định (request/response schema). Client khác không gắn được. |
| **C1 thêm** | App FastAPI + model pydantic + 2 endpoint tối thiểu + chạy uvicorn. |
| **Sau C1** | Service local gọi được bằng HTTP. Chưa compose/chroma server (C2). Chưa ACL (C7). |

```
TRƯỚC                         SAU C1
script.main() → print         HTTP → /query|/ingest → JSON pydantic
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C1 |
|---|---|---|---|
| Vào | JSON body (câu hỏi / path hoặc id ingest) | Validate pydantic | Không JWT; không multipart phức tạp bắt buộc |
| Xử lý | Gọi hàm pipeline đã có (sync hoặc async mỏng) | Orchestrate, không viết lại retrieve | Không docker; không migrate Chroma server |
| Ra | JSON: câu trả lời / trạng thái ingest + lỗi có cấu trúc | — | Không session memory (C3); không text-to-SQL (C6) |

**Hai endpoint — đừng gộp**

| Endpoint | Việc |
|---|---|
| `/query` | Hỏi → retrieve/LLM (stack hiện có) → answer |
| `/ingest` | Đưa tài liệu vào pipeline ingest hiện có → ok/skip/lỗi |

---

## D. Connection Map

| Liên hệ | Vì sao dính C1 |
|---|---|
| **B3** | Khóa: có eval/CI trước khi “mở cửa” HTTP. |
| **C2** | Compose bọc api này + Chroma server — chưa làm ở C1. |
| **C3** | Memory theo `session_id` gắn vào API sau. |
| **C7** | `HTTPBearer` + JWT — cố ý **không** làm ở C1. |
| **C4** | Re-ingest gọi qua `/ingest` sau; C1 chỉ mở cửa. |
| **A5 / C6** | Route giá / SQL là logic query sau; C1 chỉ expose. |

---

## E. Production Reality

**Phổ biến:** FastAPI (hoặc tương đương) + OpenAPI từ pydantic; health check; auth middleware; rate limit.

**C1 mức tối thiểu:** 2 route + schema + uvicorn. Đủ “có service”.

**Trade-off:** sync gọi LLM trong request → dễ timeout; production hay queue/async worker. Session giữ **đơn giản** (gọi pipeline, biết giới hạn).

---

## F. Demo vs Production

| | Session C1 (demo) | Production |
|---|---|---|
| **Build** | FastAPI local, `/query` `/ingest`, pydantic | Auth C7, compose C2, timeout/queue, observability C8 |
| **Chạy** | `uvicorn` trên máy học | Container + reverse proxy |
| **Cấm** | Coi “có API” = đã secure / đã docker / production-ready | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C1 | Học ở |
|---|---|
| Chạy multi-service ổn định | **C2** |
| Hội thoại đa turn | **C3** |
| Auth + ACL PII | **C7** |
| Retry / breaker / trace | **C8** |
| SQL HIS | **C5→C6** |

**Overengineer — đừng làm ở C1:** OAuth đầy đủ; GraphQL; microservices; thêm endpoint “cho đẹp”.

---

Đủ bức tranh → [`IMPLEMENTATION.md`](IMPLEMENTATION.md). **BUILD C1 sau khi B3 đã xong theo khóa roadmap.**
