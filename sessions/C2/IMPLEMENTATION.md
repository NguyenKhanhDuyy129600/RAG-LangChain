# C2 — Docker + Chroma server · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md).
> Code dự kiến: `docker-compose.yml` + chỉnh chỗ tạo Chroma client (store) **một điểm**.
> Trước: C1. Không seed HIS (C5). Không JWT (C7).

## Mental model (kỹ thuật)

**Invariant:** Vector DB chạy **process riêng** (Chroma server). App chỉ còn **HTTP client** tới host `chroma` trên mạng compose. Persist-dir embedded không còn là đường chính.

```
docker compose up
  api  --HttpClient-->  chroma:8000 (ví dụ)
  api  --------------->  postgres / redis (kết nối sẵn; dùng sâu ở C3/C5)
```

## Capability status (C2)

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
| Dev cần cả stack | `docker compose up` | Chạy 4 process tay không doc |
| Đổi Chroma embedded → server | Sửa **một** factory/client store | Copy-paste host khắp repo |
| Cần bảng bệnh nhân | Compose có postgres; schema = **C5** | Viết full ORM trong C2 |
| Cần auth | **C7** | BasicAuth “cho xong” lung tung |

Lib: Docker Compose; Chroma **HttpClient** (đúng API version repo đang dùng).

---

## API (lib-call chuẩn)

Ý tưởng migrate (đúng import theo version Chroma của project):

```python
# Trước (embedded) — minh họa
# client = chromadb.PersistentClient(path=...)

# Sau (server)
import chromadb
client = chromadb.HttpClient(host=os.environ["CHROMA_HOST"], port=int(os.environ["CHROMA_PORT"]))
```

Compose (khung — user điền image/port/health theo docs):

```yaml
# docker-compose.yml — services: api, chroma, redis, postgres
# api depends_on chroma (và redis/postgres nếu cần start order)
# env: CHROMA_HOST=chroma ...
```

- **Vào:** env host/port. **Ra:** cùng collection API như cũ sau khi trỏ client đúng.
- User viết: env trong compose + một chỗ đổi client; smoke `/query` qua api container.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | Viết compose 4 service (api, chroma, redis, postgres) | yaml → `compose config` ok | `docker compose config` không lỗi |
| 2 | Dockerfile/cmd chạy uvicorn C1 trong service api | image → container listen | Port api mở trong compose |
| 3 | Đổi store → HttpClient + env | host → client | Từ api ping/list collection không crash |
| 4 | Ingest nhỏ + query qua HTTP api trong compose | file/câu → answer | E2E tối thiểu không cần CLI host |
| 5 | Ghi chú volume: data chroma còn sau restart (demo) | restart chroma | Collection vẫn thấy (nếu gắn volume) |

---

## Deliverable

| | |
|---|---|
| **Code** | compose 4 service + migrate client Chroma. |
| **Ô vàng** | `compose up` → gọi `/query` (hoặc health+query) thành công. |
| **Không** | Seed HIS; JWT; Langfuse bắt buộc; qty×price. |

---

## PROVE (gợi ý)

1. `docker compose up` (hoặc up một subset có chứng minh) — api + chroma healthy.
2. Query/ingest qua api **không** dùng PersistentClient path cũ làm đường chính.
3. Nói được: postgres/redis có trong compose nhưng logic nghiệp vụ sâu ở C3/C5.

## Tự kiểm

1. Persist-dir và Chroma server khác nhau chỗ nào?
2. Vì sao chỉ sửa một chỗ client?
3. C2 xong đã có HIS schema chưa? Vì sao?
