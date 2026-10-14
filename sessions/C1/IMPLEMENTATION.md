# C1 — FastAPI service · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md).
> Code dự kiến: `src/api/` (hoặc tương đương) — app + models + 2 route.
> **Khóa:** sau B3. Chưa auth (C7), chưa docker (C2).

## Mental model (kỹ thuật)

**Invariant:** Mọi lời gọi HTTP vào bot đi qua **schema pydantic** → handler gọi **pipeline đã có** → trả JSON có cấu trúc. C1 không đổi luật ingest/retrieve.

```
Request JSON
  → BaseModel validate
  → gọi query_fn / ingest_fn (stack hiện có)
  → ResponseModel
```

## Capability status (C1)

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
| Client hỏi bot | `POST /query` + body pydantic | Expose hàm nội bộ không schema |
| Client đẩy file/path ingest | `POST /ingest` | Viết lại cascade A0 trong API |
| Cần đăng nhập | Để **C7** | Nhét JWT sớm vào C1 |
| Cần chạy trong Docker | Để **C2** | Viết compose trong C1 |

Lib: **fastapi**, **pydantic**, **uvicorn**.

---

## API (lib-call chuẩn)

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class QueryRequest(BaseModel):
    question: str
    # session_id optional — dùng thật ở C3; C1 có thể để trống hoặc bỏ qua

class QueryResponse(BaseModel):
    answer: str
    # có thể thêm sources / meta tối thiểu nếu pipeline đã trả

@app.post("/query")
def query(req: QueryRequest) -> QueryResponse:
    # gọi pipeline hiện có — user nối, không dump full body
    ...

@app.post("/ingest")
def ingest(req: ...) -> ...:
    ...
```

Chạy (ý tưởng): `uvicorn ...:app --reload` — đúng module path repo của mày.

- **Vào:** JSON theo model. **Ra:** JSON theo model (hoặc HTTP error rõ).
- User viết: map field request → tham số hàm pipeline; map kết quả → response.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | Tạo `app = FastAPI()` + health tối thiểu (optional `GET /health`) | — → 200 | `curl`/httpx health hoặc OpenAPI `/docs` mở được |
| 2 | Pydantic request/response cho `/query` | dict → model | Thiếu `question` → 422 |
| 3 | Nối `/query` → hàm trả lời hiện có | question → answer JSON | 1 câu SOP/fixture đã biết → có `answer` |
| 4 | Pydantic + `/ingest` nối pipeline ingest | path/id → status | 1 file sạch đã từng ingest → ok/skip có cấu trúc |
| 5 | Chạy uvicorn, gọi HTTP thật | HTTP → JSON | Không cần CLI `__main__` cho 2 case trên |

---

## Deliverable

| | |
|---|---|
| **Code** | App FastAPI + `/query` + `/ingest` + pydantic. |
| **Ô vàng** | Hai lệnh HTTP thay CLI cho hỏi và ingest demo. |
| **Không** | JWT; docker-compose; memory window; SQL router; qty×price. |

---

## PROVE (gợi ý)

1. `POST /query` với body hợp lệ → 200 + answer không rỗng (trên fixture/pipeline đã có).
2. Body thiếu field bắt buộc → 422 (pydantic).
3. `POST /ingest` chạy được ít nhất 1 path hợp lệ; giải thích C1 ≠ C2 ≠ C7.

## Tự kiểm

1. C1 thêm gì so với gọi script CLI?
2. Vì sao auth để C7, không nhét vào C1?
3. `/query` và `/ingest` khác trách nhiệm thế nào?
