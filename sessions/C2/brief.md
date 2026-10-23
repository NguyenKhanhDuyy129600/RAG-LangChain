# C2 — DOCKER + CHROMA SERVER · BRIEF (REVISED)

> **Mức học: BUILD + UNDERSTAND.** Không dùng số giờ để quyết định pass.
> Trước: `../C1/brief.md` · Sau: `../C3/brief.md`.
> **Đích sản phẩm:** chạy được RAG Clinic dưới dạng các service tách biệt qua Docker Compose; dữ liệu Chroma được lưu bền vững và API thật truy xuất đúng index. Cloud là **checkpoint triển khai riêng có điều kiện**, không mặc định thành công chỉ nhờ `docker compose up`.

## 1. WHY LEARN / PRODUCTION REALITY

Máy dev đang chạy FastAPI, Chroma local và có thể Ollama/Redis. Đưa code sang máy mới dễ vỡ vì localhost, thư viện và đường dẫn khác nhau. Docker/Compose giải quyết tính nhất quán môi trường và kết nối service. Nó **không tự biến một ứng dụng thành production-ready**.

```text
Client → api:8000 → Chroma HTTP server:8000 (nội bộ)
                  → Redis (chỉ khi dùng cache/history)
                  → PostgreSQL (C5 tạo schema)
                  → Embedding/LLM provider (Ollama local hoặc hosted)
```

## 2. MÀY HỌC ĐƯỢC GÌ?

1. Phân biệt **image / container / volume / network**, build vs run, host `localhost` vs tên service `chroma`.
2. Viết Dockerfile và Compose file; hiểu `ports`, `expose`, `environment`, `volumes`, `depends_on`, `healthcheck`.
3. Tách **Chroma persistent local** thành **Chroma server + client**, giữ `collection_name`, embedding model và dữ liệu index đúng.
4. Dùng **factory/config** cho vector store; không viết hard-coded host/port khắp các module.
5. Kiểm tra persistence, health, startup và hạ tầng khi một service chết/restart.
6. Quản lý secrets/config: `.env.example`, `.gitignore`, build không chứa API key, runtime env injection; biết khi nào dùng secret manager.
7. Hiểu deployment cloud thực tế: app cần kết nối vector store, Redis/Postgres, embedding/LLM endpoint; filesystem có thể ephemeral; IAM/auth/network/storage khác local.
8. Biết giới hạn: Docker image nhẹ không đồng nghĩa API chạy đúng; healthcheck không kiểm tra mọi business function.

## 3. SCOPE / DEPENDENCIES

| Service | Vai trò tại C2 | Must-have |
|---|---|---|
| `api` | C1 HTTP layer | image build được, env hợp lệ, gọi Chroma được |
| `chroma` | vector store server | health + persistent volume |
| `redis` | thành phần nền cho cache/session | có trong compose nếu đang dùng; không ép chức năng C3 hoàn thành tại C2 |
| `postgres` | nền cho HIS C5 | container kết nối được; chưa seed schema |
| Ollama/embedding provider | tạo/query vectors | **phải được cấu hình hoạt động từ bên trong API container**; `localhost` của container không phải máy host |

**Tách health:** `/health` kiểm tra tiến trình; `/ready` (hoặc lệnh smoke test) kiểm tra Chroma + embedding/provider thực sự sử dụng được. Không nhầm service `healthy` với end-to-end `query` thành công.

## 4. BUILD FLOW

1. **Map dependencies thực tế:** API đang import Chroma persistent-dir, Ollama, Redis, OpenAI… cái nào cần chạy trong mạng Docker? Ghi sơ đồ và env.
2. **Dockerfile API:** base image phù hợp, pin dependencies, không copy `.env` hay store cũ vào image; `.dockerignore`; chạy dưới user không phải root nếu khả thi. Multi-stage dùng **khi mang lại lợi ích đo được** (ví dụ build dependencies), không phải nghi thức bắt buộc.
3. **Compose:** api + chroma + redis + postgres theo thiết kế roadmap; volumes cho dữ liệu bền, network nội bộ; cổng public tối thiểu.
4. **Healthcheck thiết thực:** với service có health endpoint/probe phù hợp; `depends_on: condition: service_healthy` khi có health check thực. Không dùng `sleep` giả lập readiness.
5. **Chroma factory:** dùng `chromadb.HttpClient(host="chroma", port=8000)` truyền cho integration `langchain_chroma.Chroma(...)` hoặc cấu hình client-server phù hợp phiên bản đang dùng. Giữ nguyên contract truy vấn/retriever.
6. **Migration dữ liệu:** tạo index mới bằng pipeline đã có hoặc migrate có kiểm tra; không kỳ vọng volume persist-dir tự xuất hiện trong server Chroma rồi luôn tương thích. Ghi `embedding_model`, `collection_name`, số documents trước/sau.
7. **Kiểm tra service:** restart Chroma, xác nhận collection và query vẫn có dữ liệu; stop Chroma, API phải có lỗi rõ; khởi động lại khôi phục được.
8. **Security config:** `.env.example` không chứa secrets thật; kiểm tra `.gitignore`, `.dockerignore`; không public Postgres/Redis/Chroma không có auth.
9. **Cloud architecture note:** đề xuất một phương án triển khai cụ thể, gồm storage bền vững và embedding/LLM endpoint. Chỉ thực hiện deploy live khi các phụ thuộc đã sẵn và chi phí phù hợp.

## 5. CLOUD — PHÂN BIỆT DEMO VÀ HỆ THỐNG ĐẦY ĐỦ

`docker compose` **không tự deploy nguyên 4 service lên Cloud Run**. Cloud Run chạy container service và filesystem thường không thích hợp để lưu Chroma persistent data lâu dài. Nếu dùng Cloud Run, phải thiết kế lại nơi lưu Chroma/Postgres/Redis, quyền truy cập và embedding endpoint. Repo hiện dùng OllamaEmbeddings với `OLLAMA_BASE_URL`; cloud API không gọi được localhost Ollama ở máy dev trừ khi có một endpoint phù hợp.

**Core C2:** chạy local nhiều service thật, bảo toàn dữ liệu, hiểu cloud architecture. **Cloud deployed demo** là bước xây dựng portfolio riêng nếu đã có provider + storage + secrets phù hợp; tuyệt đối không mở public API chưa có auth (C7).

## 6. TEST / FAILURE CASES

- [ ] `docker compose config` pass, `docker compose up` chạy được.
- [ ] API container gọi được Chroma server bằng service name; không còn phụ thuộc vào path persist local cũ.
- [ ] Query E2E thành công sau khi index đã nạp, có sources hợp lệ.
- [ ] Restart Chroma không làm mất data; verify số lượng và 1 truy vấn.
- [ ] Chroma unavailable → API báo lỗi hạ tầng có thể hiểu, không nuốt lỗi.
- [ ] `.env`/API key không có trong Git hoặc Docker image.
- [ ] Ghi rõ cách API container kết nối embedding provider hiện tại.
- [ ] Có `README` hướng dẫn `compose up`, nạp fixture, query smoke test, cleanup.

## 7. INTEGRATION CHECKPOINT

**Trước C2:** API C1 chạy trên máy dev. **Sau C2:** API + vector DB chạy tách process, cấu hình qua env, có storage bền, gọi qua Docker network; chứng minh bằng một câu hỏi thực tế sau restart. Nếu `/health` pass mà `/query` fail thì **C2 chưa hoàn thành**.

## 8. BUILD LATER / KHÔNG BUILD

- Không bắt buộc tất cả healthcheck phải cùng một implementation, không ép image < 500 MB nếu không phù hợp thư viện OCR/ML.
- Không học Kubernetes, Terraform, ECS và Cloud Run cùng lúc.
- C3/C5 mới sử dụng sâu Redis/Postgres. C7 xử lý auth/ACL; C8 theo dõi latency, cost, trace.

## 9. TỰ KIỂM

1. Tại sao `localhost` trong API container không trỏ tới Chroma hoặc Ollama trên host?
2. Chroma local persistent-dir khác server-mode về kết nối và cách quản lý dữ liệu như thế nào?
3. Tại sao `depends_on` và healthcheck không thay được end-to-end test?
4. Nếu redeploy API nhưng volume Chroma không còn, bot trả lời được không?
5. Vì sao cloud demo của RAG có thể cần thay embedding/DB architecture?
