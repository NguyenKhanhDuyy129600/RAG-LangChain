# C2 — Docker + Chroma server · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: **Serve multi-process**. Trước: [`../C1/brief.md`](../C1/brief.md). Sau: [`../C3/brief.md`](../C3/brief.md).

## A. Big Picture

**Doanh nghiệp đang giải:** API (C1) và Chroma cùng process / persist thư mục local → khó deploy, khó scale, mất dữ liệu khi đổi máy. Cần **compose**: api + chroma server + redis + postgres cùng mạng Docker.

**C2 nằm đâu:** sau FastAPI local (C1). **Trước** memory (C3), seed HIS (C5 dùng postgres đã có trong compose).

```
C1: uvicorn + Chroma persist-dir (cùng máy)
        │
        ▼
   ★ C2: docker compose
        api ──► chroma (server)
         │         redis
         └─────── postgres
```

**Nếu không có C2:** demo vẫn “chỉ chạy trên laptop một process”; không có đường migrate store rõ ràng.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C2** | C1: FastAPI local. Vector store kiểu persist directory / embedded. |
| **Vấn đề** | Đổi máy / restart / nhiều service → đường dẫn persist và lifecycle rối. |
| **C2 thêm** | `docker-compose.yml` đủ 4 service; **một chỗ** đổi client Chroma sang server. |
| **Sau C2** | `compose up` → api nói chuyện chroma qua network. Schema/seed Postgres = C5. |

```
TRƯỚC                              SAU C2
app + PersistentClient(path)       app → HttpClient(host=chroma)
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C2 |
|---|---|---|---|
| Vào | Image/Dockerfile api + env | — | Không viết JWT (C7) |
| Xử lý | Compose network, volume, health | Migrate store client | Không seed bảng bệnh nhân (C5) |
| Ra | Stack chạy: api reachable, chroma reachable | — | Không Langfuse full (C8); có thể để port trống hoặc stub |

**Migrate = đổi cách nối store, không đổi toàn bộ ingest logic.**

---

## D. Connection Map

| Liên hệ | Vì sao dính C2 |
|---|---|
| **C1** | Service api là một service trong compose. |
| **C5** | Postgres trong compose → schema/seed sau. |
| **C3** | Redis có thể giữ cache/session phụ — nhớ: **state hội thoại ≠ semantic cache**. |
| **C8** | Langfuse hay thêm service sau; C2 tối thiểu 4 service roadmap. |
| **C4** | Upsert vẫn vào Chroma — giờ qua server. |

---

## E. Production Reality

**Phổ biến:** compose/k8s; vector DB tách; secret qua env; healthcheck; volume backup.

**C2 mức tối thiểu:** 4 service + migrate client. Đủ demo link.

**Trade-off:** all-in-one compose dễ học, chưa HA. Session không làm k8s.

---

## F. Demo vs Production

| | Session C2 (demo) | Production |
|---|---|---|
| **Build** | compose api/chroma/redis/postgres; HttpClient | HA, backup, secret manager, resource limit |
| **Data** | Volume local / reset được | Persist có backup + migration plan |
| **Cấm** | Coi `compose up` = production-ready / đã auth | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C2 | Học ở |
|---|---|
| Bảng HIS + seed | **C5** |
| Auth trên API | **C7** |
| Tracing cost | **C8** |
| Memory phiên | **C3** |

**Overengineer — đừng làm ở C2:** Kubernetes; service mesh; RAPTOR/GraphRAG (elective); nhồi Langfuse bắt buộc nếu chưa tới C8.

---

Đủ bức tranh → [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
