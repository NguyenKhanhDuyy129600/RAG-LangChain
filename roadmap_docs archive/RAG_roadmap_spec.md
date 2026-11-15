# RAG Clinic — Roadmap Spec: Level 1 → 4

**Domain:** Clinic (thẩm mỹ/y tế)  
**Provider:** Hybrid — Embedding local (`bge-m3` via Ollama) + 
LLM cloud (GPT-4o)  
**Infra:** Tăng dần theo từng Level (không Docker từ đầu)

---

## 🗺️ Bản đồ tổng thể (đọc trước khi vào chi tiết)

```
LEVEL 1 ─── Python thuần + Chroma embedded + Ollama + GPT-4o
   │          → Chatbot FAQ tĩnh, biết trả lời SOP/bảng giá
   │
LEVEL 2 ─── += Cohere Rerank + Redis + Golden Dataset + Ragas
   │          → Tư vấn chính xác bảng giá phức tạp, có citation, có eval tự động
   │
LEVEL 3 ─── Docker hóa + Chroma server + Postgres + Langfuse + PII engine
   │          → Kết nối HIS/CRM, phân quyền phòng ban, fault tolerant, trace được
   │
LEVEL 4 ─── LangGraph + Multi-agent + SLM guardrail + Human-in-the-loop
              → Agent tự đặt lịch, hội chẩn, cảnh báo bác sĩ
```

---

## LEVEL 1 — Naive RAG: Chatbot FAQ Tĩnh

### Deliverable
- Chatbot trả lời ~40-50% câu hỏi lặp (giờ, địa chỉ, quy trình đăng ký)
- Nhân viên mới tự tra quy định mà không cần hỏi quản lý

### Hạ tầng (chưa có Docker)

```
máy local
├── Python venv
├── Ollama   (service local — chạy bge-m3 để embed)
└── Chroma   (embedded, lưu trong ./chroma_db)
                            ↓
                        GPT-4o (cloud — sinh câu trả lời)
```

### Thư mục

```
rag-clinic/
├── .env                  # chứa key thật, KHÔNG commit
├── .env.example          # mẫu
├── requirements.txt
├── data/raw/             # PDF SOP, bảng giá
├── data/processed/       # markdown sau khi clean
└── src/
    ├── config.py         # Settings class, load .env, validate
    ├── ingestion/
    │   ├── loader.py     # đọc PDF → text (PyPDF)
    │   ├── cleaner.py    # remove boilerplate, normalize whitespace
    │   └── chunker.py    # Fixed-size chunk (512 tokens, overlap 50)
    ├── pipeline/
    │   ├── embedder.py   # OllamaEmbeddings(model="bge-m3")
    │   ├── store.py      # Chroma init + add_documents
    │   └── retriever.py  # similarity search, top_k=5
    └── main.py           # CLI: python main.py "câu hỏi"
```

### Thư viện (requirements.txt)

```txt
langchain
langchain-community
langchain-chroma
langchain-ollama
langchain-openai
chromadb
pypdf
python-dotenv
```

### Bước triển khai (theo thứ tự)

| Step | File | Việc cần làm |
|------|------|--------------|
| 0 | `.env` + `config.py` | Setup môi trường, validate key |
| 1 | `ingestion/loader.py` | Load PDF → `List[Document]` |
| 2 | `ingestion/cleaner.py` | Xóa header/footer, normalize |
| 3 | `ingestion/chunker.py` | `RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=50)` |
| 4 | `pipeline/embedder.py` | `OllamaEmbeddings(model="bge-m3", base_url=...)` |
| 5 | `pipeline/store.py` | `Chroma.from_documents(...)` lưu `./chroma_db` |
| 6 | `pipeline/retriever.py` | `.as_retriever(search_kwargs={"k": 5})` |
| 7 | `main.py` | Chain: query → embed → search → prompt → GPT-4o → print |

### Config đại diện

```python
# src/config.py
class Settings:
    OPENAI_API_KEY     = os.getenv("OPENAI_API_KEY")
    OLLAMA_BASE_URL    = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    EMBEDDING_MODEL    = os.getenv("EMBEDDING_MODEL", "bge-m3")
    LLM_MODEL          = os.getenv("LLM_MODEL", "gpt-4o")
    CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    CHUNK_SIZE         = int(os.getenv("CHUNK_SIZE", 512))
    CHUNK_OVERLAP      = int(os.getenv("CHUNK_OVERLAP", 50))
    TOP_K              = int(os.getenv("TOP_K", 5))
```

### Hallucination control

- System Prompt: *"Chỉ trả lời dựa vào context. Nếu không có thông tin, nói 'Tôi không tìm thấy thông tin này trong tài liệu.'"*

### Known limitations (sẽ fix ở Level 2)

- Bảng giá PDF → text phẳng → giá dịch vụ hay bị lẫn cột
- Không có citation — khách hỏi "lấy thông tin từ đâu?" không trả lời được
- Không đo được chất lượng tự động
- Cache = 0, mỗi câu hỏi giống nhau gọi LLM lại từ đầu

---

## LEVEL 2 — Advanced RAG: Tư vấn Chính xác + FinOps

### Deliverable
- Đọc đúng bảng giá có cấu trúc phức tạp (giá gốc / member / combo)
- Câu trả lời kèm citation (số trang, tên tài liệu)
- Latency < 50ms cho câu hỏi lặp lại
- Hệ thống tự đánh giá chất lượng, chặn deploy nếu Faithfulness < 0.85

### Hạ tầng (thêm vào Level 1)

```
Level 1 base
    += Redis (local/Docker single container)  — Semantic cache
    += Cohere API                              — Cross-encoder rerank
    += Ragas + datasets                        — Offline eval
```

### Thư mục (delta so với L1)

```
rag-clinic/
└── src/
    ├── ingestion/
    │   ├── parser.py        # THÊM: LlamaParse/Unstructured cho bảng biểu PDF
    │   ├── cleaner.py       # THÊM: Acronym resolution (ĐBCL→Đảm bảo chất lượng)
    │   ├── chunker.py       # THÊM: MarkdownHeaderSplitter + SemanticChunker
    │   └── enricher.py      # THÊM: inject metadata vào mỗi chunk
    ├── pipeline/
    │   ├── retriever.py     # THÊM: HybridRetriever (BM25 + Vector, RRF fusion)
    │   ├── reranker.py      # THÊM: CohereRerank(model="rerank-multilingual-v3.0")
    │   ├── cache.py         # THÊM: RedisSemanticCache
    │   └── generator.py     # THÊM: Pydantic output (answer + citations + confidence)
    └── eval/
        ├── golden_dataset/  # 500-1000 QA pairs
        ├── generate_qa.py   # dùng GPT-4o sinh QA từ chunks
        └── run_eval.py      # Ragas: faithfulness, answer_relevance, context_precision
```

### Thư viện thêm vào

```txt
# Level 2 additions
langchain-cohere
cohere
redis
ragas
datasets
unstructured[pdf]        # hoặc llama-parse nếu có key
rank-bm25                # BM25 sparse retrieval
```

### Metadata schema (mỗi chunk)

```python
# mỗi Document được inject metadata này trước khi vào Chroma
{
    "source"        : "bang_gia_dich_vu_2025.pdf",
    "department"    : "kinh_doanh",
    "page"          : 3,
    "parent_section": "Bảng giá dịch vụ Laser",
    "chunk_id"      : "bg_laser_003",
    "effective_date": "2025-01-01"
}
```

### Output schema (Pydantic)

```python
class RAGOutput(BaseModel):
    answer          : str
    citations       : List[str]   # chunk_id list
    confidence_score: float       # 0.0 - 1.0
    # nếu thiếu thông tin → answer="KHÔNG_ĐỦ_THÔNG_TIN", confidence=0.0
```

### Token budgeting (áp dụng ngay từ L2)

```
System Prompt + Schema spec  : ~1,500 tokens
User Query + Chat History    : ~2,000 tokens (WindowBuffer 5 lượt)
RAG Context (3-5 chunk)      : ~4,000-6,000 tokens
Output generation            : ~1,000 tokens
─────────────────────────────────────────────
Tổng ≤ 10,500 tokens/request
```

### Eval pipeline

```
data/raw/*.pdf
    → [GPT-4o sinh QA] → eval/golden_dataset/*.json (500-1000 pairs)
    → [SME Clinic review] → chốt Golden Dataset
    → CI: mỗi lần đổi code → chạy Ragas → fail if Faithfulness < 0.85
```

### Hallucination control (nâng cấp)

- Re-ranker đẩy chunk điểm cao lên đầu context → fix "Lost in the Middle"
- Hard-rule citation validation: loại bỏ chunk_id LLM bịa không có trong retrieved list
- Pydantic schema ép output đúng format — sai → auto-retry

### Known limitations (sẽ fix ở Level 3)

- Không kết nối được dữ liệu động (lịch hẹn, hạng thẻ của bệnh nhân cụ thể)
- Không có phân quyền phòng ban — mọi user đều thấy mọi tài liệu
- Không có tracing — không biết request nào chậm, tốn bao nhiêu token
- Khi Cohere API down → toàn bộ pipeline crash

---

## LEVEL 3 — Modular RAG: Enterprise-grade + Bảo mật Y tế

### Deliverable
- Trả lời câu hỏi về dữ liệu ĐỘNG của bệnh nhân (lịch hẹn, hạng thẻ) — kết nối HIS/CRM
- Phân quyền: Lễ tân thấy SOP, Kế toán thấy báo cáo, Bác sĩ thấy hồ sơ lâm sàng
- PII không rời hạ tầng (yêu cầu compliance y tế)
- Trace được từng request: latency ms, token, cost

### Hạ tầng (Docker hóa toàn bộ)

```
docker-compose.yml
├── api          (FastAPI, async)        — orchestration, expose REST
├── chroma       (server mode, port 8001)— Vector DB tách khỏi process
├── postgres     (port 5432)            — HIS/CRM: bệnh nhân, lịch hẹn, thẻ
├── redis        (port 6379)            — Semantic cache + rate limit
└── langfuse     (port 3000)            — Tracing, cost dashboard
```

### Thư mục (delta so với L2)

```
rag-clinic/
├── docker-compose.yml
├── .env
└── src/
    ├── core/
    │   ├── security.py      # THÊM: PII redaction (Presidio), JWT decode, ACL filter
    │   └── middleware.py    # THÊM: rate limit, request logging
    ├── ingestion/
    │   └── loader.py        # THÊM: multi-source (SQL connector, API connector)
    ├── pipeline/
    │   ├── router.py        # THÊM: SemanticRouter (vector_search / sql / graphrag)
    │   ├── sql_retriever.py # THÊM: Text-to-SQL cho HIS/CRM Postgres
    │   ├── graph_retriever.py# THÊM: GraphRAG (nếu cần global query)
    │   └── fallback.py      # THÊM: Circuit breaker + Degradation ladder
    └── api/
        └── main.py          # THÊM: FastAPI app, /query endpoint, /ingest endpoint
```

### Thư viện thêm vào

```txt
# Level 3 additions
fastapi
uvicorn
asyncpg           # async Postgres
sqlalchemy
presidio-analyzer # PII detection (chạy local)
presidio-anonymizer
langfuse          # self-host tracing
python-jose       # JWT decode
tenacity          # retry + exponential backoff
```

### ACL Metadata (2 vòng bảo mật)

```python
# Vòng 1: inject vào mỗi chunk khi ingestion
{
    "tenant_id"       : "clinic_main",
    "department_allowed": ["bac_si", "quan_ly"],  # ["all"] = public
    "security_level"  : 2,   # 1=nhân viên, 2=quản lý, 3=BGĐ
    "pii_redacted"    : True  # xác nhận đã chạy qua Presidio
}

# Vòng 2: filter tại query time (từ JWT token)
metadata_filter = {
    "$and": [
        {"tenant_id": {"$eq": decoded_jwt["tenant_id"]}},
        {"department_allowed": {"$in": ["all", decoded_jwt["department"]]}}
    ]
}
```

### PII Pipeline (xử lý TRƯỚC khi embed)

```
[PDF raw]
  → Presidio Analyzer (local, detect: PHONE, ID_CARD, EMAIL, ...)
  → Presidio Anonymizer (replace bằng <PHONE_NUMBER>, <ID_CARD>)
  → [text đã ẩn danh] → embed → Chroma
```

### Semantic Router logic

```
Câu hỏi → Classifier (embedding similarity hoặc LLM)
  → "lịch hẹn của tôi" / "hạng thẻ" / "số dư điểm"
        → SQL Retriever (Postgres HIS/CRM)
  → "xu hướng biến chứng" / "tổng hợp toàn bộ"
        → GraphRAG
  → còn lại
        → Vector Search (Chroma)
```

### Graceful Degradation Ladder

```
Mức 1 (Normal) : Hybrid Search + Cohere Rerank + GPT-4o       — full accuracy
Mức 2 (Cohere↓): Bỏ Rerank → Top 3 Chroma trực tiếp           — accuracy ~80%
Mức 3 (Chroma↓): Full-text search trên Postgres               — accuracy ~50%
Mức 4 (All↓)   : Static FAQ + thông báo "hệ thống bận"        — 0 crash lên UI
```

### Langfuse trace (tự host)

- Mỗi request trace: route → retrieval ms → rerank ms → LLM ms → total cost USD
- Dashboard alert nếu: cost/request > $0.05 hoặc latency P95 > 3s

### Known limitations (sẽ fix ở Level 4)

- Chỉ trả lời, không tự thực hiện hành động (đặt lịch, kê đơn)
- Không tự sửa lỗi nếu retrieval trả về kết quả kém
- Câu hỏi phức tạp đa bước ("vừa tra lịch vừa đề xuất liệu trình") phải hỏi lại user

---

## LEVEL 4 — Agentic RAG: AI Agent Tự vận hành

### Deliverable
- Agent tự đặt lịch vào HIS sau khi kiểm tra lịch trống + phác đồ hồi phục
- Hội chẩn ảo: tự gom bệnh án + ảnh + dược thư → đề xuất phác đồ cho bác sĩ
- Human-in-the-loop: kê đơn/tư vấn y khoa chuyên sâu cần Bác sĩ approve
- Kill-switch: SLM chạy song song detect hallucination medical realtime

### Hạ tầng (thêm vào Level 3)

```
Level 3 base
    += LangGraph  — State Machine điều phối Agent
    += CrewAI     — Multi-agent coordination (optional, hoặc dùng LangGraph thuần)
    += Llama-Guard/SLM  — Guardrail model chạy local
    += WebSocket/SSE    — Streaming response về client
```

### Thư mục (delta so với L3)

```
rag-clinic/
└── src/
    ├── agents/
    │   ├── planner.py        # Agent lên kế hoạch (Plan-and-Solve)
    │   ├── searcher.py       # Agent tìm kiếm (Vector + SQL + Web)
    │   ├── critic.py         # Agent bắt lỗi, validate bằng chứng
    │   ├── writer.py         # Agent viết output cuối
    │   └── booking.py        # Agent đặt lịch (gọi HIS API)
    ├── graph/
    │   ├── state.py          # LangGraph State schema
    │   ├── nodes.py          # Các node (retrieve, reflect, write, human_pause)
    │   └── workflow.py       # Định nghĩa edges + conditional routing
    ├── guardrail/
    │   └── slm_checker.py    # Llama-Guard hoặc custom SLM chạy local
    └── hitl/
        └── approval.py       # Human-in-the-loop: pause → push notification → resume
```

### LangGraph State Machine (logic cốt lõi)

```
START
  ↓
[Planner] → lên danh sách tool cần gọi
  ↓
[Searcher] → gọi tool (Vector/SQL/Web/HIS)
  ↓
[Critic] → đánh giá: Is_Supported=True/False
  ↓
  ├── False → quay lại [Searcher] (max 3 vòng)
  └── True  →
        ↓
       [Sensitivity Check] → action nhạy cảm? (kê đơn, xóa data)
        ├── Yes → [Human Pause] → đợi Bác sĩ Approve → [Writer]
        └── No  → [Writer] → streaming output → END
```

### SLM Guardrail (chạy song song)

```python
# Khi LLM đang stream tokens, SLM chạy song song kiểm tra
async def guardrail_stream(token_stream):
    buffer = ""
    async for token in token_stream:
        buffer += token
        if len(buffer) > 50:  # check mỗi 50 token
            score = await slm_check(buffer)  # Llama-Guard local
            if score["hallucination"] > 0.85:
                raise HallucinationDetected()  # ngắt stream, trigger fallback
        yield token
```

### Human-in-the-loop Flow (Bác sĩ approve)

```
Agent soạn xong phác đồ đề xuất
  → LangGraph dừng tại node [human_pause]
  → Push notification lên dashboard Bác sĩ (Langfuse webhook)
  → Bác sĩ review → bấm "Approve" / "Reject" / "Sửa"
  → LangGraph resume từ checkpoint đó
  → [Writer] gửi output đã approved về client
```

### Corrective RAG (tự sửa lỗi)

```python
# Trong node [Critic]
if confidence < 0.7:
    if source == "internal_db":
        # data nội bộ kém → thử thêm web search
        trigger_tool("web_search", query=original_query)
    elif source == "web":
        # web kém → flag "KHÔNG ĐỦ BẰNG CHỨNG", không đoán mò
        return {"is_supported": False, "reason": "no_evidence"}
```

---

## 📊 Ma trận so sánh kỹ thuật (toàn bộ 4 Level)

| Tiêu chí | Level 1 | Level 2 | Level 3 | Level 4 |
|----------|---------|---------|---------|---------|
| **Hạ tầng** | Python venv | venv + Redis | Docker multi-service | += LangGraph + SLM |
| **Vector DB** | Chroma embedded | Chroma embedded | Chroma server | Chroma server |
| **Embedding** | bge-m3 (Ollama) | bge-m3 (Ollama) | bge-m3 (Ollama) | bge-m3 (Ollama) |
| **LLM** | GPT-4o | GPT-4o | GPT-4o | GPT-4o + SLM local |
| **Chunking** | Fixed-size 512 | Markdown + Semantic + Parent-Child | Multi-modal aware | Adaptive per doc-type |
| **Retrieval** | Dense (cosine) | Hybrid (BM25+Vector, RRF) | Routing (Vector/SQL/Graph) | Agent chọn tool |
| **Reranking** | Không | Cohere Cross-Encoder | Cohere + Metadata filter | Tự reflect |
| **Data sources** | PDF text thuần | PDF + bảng cấu trúc | + Postgres HIS/CRM | + Web search realtime |
| **PII** | Không | Không | Presidio redact trước embed | + Dynamic masking |
| **Auth/ACL** | Không | Không | JWT + Metadata 2 vòng | += HITL approval |
| **Cache** | Không | Redis Semantic | Redis Semantic | Redis Semantic |
| **Observability** | print() | Ragas offline | Langfuse tracing + alerts | + Session tracking |
| **Fault tolerance** | Crash nếu lỗi | try/except cơ bản | Circuit breaker + Ladder | + Agent self-correct |
| **Hallucination control** | System prompt | Re-rank + Citation validate | + Guardrails schema | + SLM realtime kill-switch |
| **Action** | Chỉ trả lời | Chỉ trả lời | Chỉ trả lời | Đặt lịch, kê đề xuất |

---

## ⚠️ Các điểm không thể đảo ngược (quyết định trước khi code)

| Quyết định | Lý do không thể đảo ngược | Đã chốt |
|-----------|--------------------------|---------|
| Embedding model | Đổi model = re-index toàn bộ Vector DB | `bge-m3` local ✅ |
| Chroma mode | L1-L2 embedded → L3 server; cần refactor `store.py` | Chấp nhận ✅ |
| Schema metadata chunk | Thêm field sau → phải re-ingest toàn bộ | Dùng schema ở trên ✅ |
| Provider PII | Nếu dùng cloud embed → không thể đảm bảo PII | Embed local ✅ |

---

## 🔑 Biến môi trường (toàn bộ từ L1→L4)

```env
# ── Shared ──────────────────────────────────
OPENAI_API_KEY=sk-...
OLLAMA_BASE_URL=http://localhost:11434
EMBEDDING_MODEL=bge-m3
LLM_MODEL=gpt-4o
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K=5

# ── Level 2 ──────────────────────────────────
COHERE_API_KEY=...
REDIS_URL=redis://localhost:6379
SEMANTIC_CACHE_THRESHOLD=0.95

# ── Level 3 ──────────────────────────────────
CHROMA_HOST=chroma          # Docker service name
CHROMA_PORT=8001
POSTGRES_URL=postgresql+asyncpg://user:pass@postgres:5432/clinic
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=http://langfuse:3000
JWT_SECRET=...

# ── Level 4 ──────────────────────────────────
GUARDRAIL_MODEL=llama-guard  # via Ollama local
HITL_WEBHOOK_URL=http://dashboard:4000/approve
MAX_AGENT_LOOPS=5
```

---

## 📅 Gợi ý thứ tự học (micro-step per session)

> **⚠️ Lộ trình học Python + RAG (ưu tiên đọc):** [`LEARNING_PATH.md`](./LEARNING_PATH.md)  
> User **restart Level 1 từ S0** — mỗi session có block Python (P) trước RAG (S).  
> Quy tắc AI ↔ user: [`../CLAUDE.md`](../CLAUDE.md)

> **Ký hiệu:** 📚 = session học lý thuyết (không code) | 💻 = session viết code | **P** = Python căn bản (xem LEARNING_PATH)
> Mỗi session 📚 là điều kiện tiên quyết để code session 💻 ngay sau nó.

---

### Level 1 — Naive RAG (6 sessions)

```
📚 S0:  Nền tảng Vector & Embedding
        - Embedding là gì: "Giá laser môi" → [0.23, -0.45, ...1024 số]
        - Cosine similarity vs Dot Product — tại sao không dùng SQL LIKE
        - Chroma internals: collection, HNSW index, persist flow
        - Ollama: pull model, API format, cold-start latency

💻 S1:  Setup env + config.py + test Ollama embed (hello world)
💻 S2:  loader.py + cleaner.py (đọc PDF Clinic thật)
💻 S3:  chunker.py + store.py (chunk → Chroma)
💻 S4:  retriever.py + main.py (search + GPT-4o trả lời)
💻 S5:  Test 10 câu hỏi thật → ghi Known Issues → chuẩn bị lên L2
```

---

### Level 2 — Advanced RAG (13 sessions)

```
📚 S6:  Chunking nâng cao
        - Fixed-size vs Markdown Header vs Semantic vs Parent-Child — khi nào dùng cái nào
        - Contextual Retrieval (Anthropic 2024): trước khi embed mỗi chunk, LLM sinh
          1 đoạn "context" mô tả chunk nằm ở đâu trong tài liệu lớn → giảm retrieval fail 49%
        - Late Chunking (Jina 2024): embed cả doc trước → pool lấy chunk embedding sau
          → chunk không bị "mù" context toàn tài liệu

💻 S7:  parser.py nâng cao — LlamaParse/Unstructured cho bảng giá PDF Clinic
💻 S8:  chunker.py nâng cấp: MarkdownHeader + Parent-Child + Contextual Retrieval wrapper

📚 S9:  Retrieval nâng cao
        - BM25 internals: TF-IDF nâng cao, tại sao sparse + dense > dense alone
        - Bi-Encoder (embed độc lập) vs Cross-Encoder (score cặp) — tại sao Cohere chính xác hơn
        - RRF (Reciprocal Rank Fusion): gộp 2 ranking list — công thức + tại sao dùng 1/(k+rank)
        - HyDE: LLM generate câu trả lời giả → embed câu đó để search → giải quyết vocabulary mismatch
        - Sub-Query Decomposition: bẻ "giá laser + thời gian hồi phục" → 2 query riêng
        - RAG-Fusion: generate 4 query biến thể song song → retrieve riêng → RRF gộp lại

💻 S10: Hybrid retriever (BM25 + Vector + RRF)
💻 S11: HyDE + Sub-Query Decomposition + RAG-Fusion — thêm vào pre-retrieval pipeline
💻 S12: Cohere reranker + Pydantic output + citation validation (hard-rule)

📚 S13: FinOps & Cost Engineering
        - Token budgeting: tại sao nhét 128k token vào context phá accuracy (Lost in the Middle)
        - Prompt Caching: static parts đầu prompt → 50% cost giảm, cache TTL 5 phút
        - Semantic Caching (Redis): cosine > 0.95 → trả cache, không gọi LLM
        - LLMLingua / Prompt Compression: cắt từ thừa trong chunk giữ nguyên nghĩa

💻 S14: Redis semantic cache + Prompt Caching setup
💻 S15: Golden dataset generation script (GPT-4o sinh QA pairs từ PDF Clinic)
💻 S16: Ragas eval (faithfulness, answer_relevance, context_precision) + CI hard guardrail
```

---

### Level 3 — Modular RAG (14 sessions)

```
📚 S17: Docker & RAPTOR
        - Docker networking: bridge network, service name resolution, health check, volume
        - RAPTOR (Stanford 2024): xây cây tóm tắt đệ quy
          raw chunks → cluster (UMAP+GMM) → LLM summarize mỗi cluster → lên tầng trên
          → trả lời được cả câu chi tiết lẫn câu "xu hướng toàn năm" mà không cần GraphRAG
        - Tại sao RAPTOR giải quyết vấn đề Global Query tốt hơn chỉ dùng Vector Search

💻 S18: docker-compose.yml (api + chroma-server + postgres + redis + langfuse)
💻 S19: Migrate store.py → Chroma client-server mode (1 chỗ duy nhất cần sửa)

📚 S20: PostgreSQL & Auth pattern
        - Schema design cho HIS/CRM Clinic: bệnh nhân, lịch hẹn, thẻ thành viên, điểm tích lũy
        - JWT structure: decode → extract {tenant_id, department, role} → inject filter
        - RBAC pattern: row-level security tại DB vs filter tại application layer — tradeoff

💻 S21: Postgres schema + seed data (dữ liệu giả Clinic)
💻 S22: PII Presidio pipeline (detect + anonymize trước khi embed)
💻 S23: JWT ACL + Metadata filter 2 vòng (Chroma + FastAPI middleware)

📚 S24: Routing, SQL, Graph
        - Semantic Router: embedding-based classifier vs LLM-based — latency vs accuracy tradeoff
        - Text-to-SQL pattern: schema injection vào prompt, few-shot examples, validation loop
        - GraphRAG: entity extraction (spaCy hoặc LLM) → Neo4j/NetworkX schema
          → khi nào GraphRAG vs RAPTOR: GraphRAG cho quan hệ thực thể, RAPTOR cho tóm tắt nội dung

💻 S25: Semantic Router (phân loại: vector_search / sql / graphrag)
💻 S26: SQL Retriever (Text-to-SQL → Postgres HIS/CRM)
💻 S27: RAPTOR pipeline (xây summary tree cho corpus Clinic)
💻 S28: Circuit breaker (tenacity) + Graceful Degradation Ladder
```

---

### Level 4 — Agentic RAG (13 sessions)

```
📚 S29: LangGraph & Agent Patterns
        - LangGraph: StateGraph, Node, Edge, conditional_edge, interrupt, checkpointing
        - ReAct vs Plan-and-Solve: ReAct = hành động → observe → next; PaS = lên plan đầy đủ trước
        - Adaptive RAG: meta-router trước pipeline — câu đơn giản → bypass RAG, trả thẳng
          → tiết kiệm 30-40% token cho những câu hỏi lặp kiểu "giờ mở cửa?"
        - Multi-hop RAG: chain retrieval — dùng kết quả A để query tiếp B
          Ví dụ: "Bác sĩ X làm dịch vụ Y có kinh nghiệm không?" 
          → hop1: lấy profile Bác sĩ X → hop2: query bằng specialization của X

💻 S30: LangGraph State schema + basic nodes (Planner, Searcher, Writer)
💻 S31: Adaptive RAG node — meta-decision "có cần retrieval không?"

📚 S32: Tool Calling & Multi-hop
        - LangChain Tools vs OpenAI function calling — cơ chế, khi nào dùng cái nào
        - Multi-hop chain pattern trong LangGraph: intermediate state → re-query
        - Corrective RAG (CRAG): confidence < threshold → trigger web search (Tavily API)

💻 S33: Critic Agent + self-reflection loop (Is_Supported check)
💻 S34: Multi-hop RAG chain (Searcher → intermediate → Searcher tiếp theo)
💻 S35: Booking Agent (gọi HIS API — đặt lịch thật)
💻 S36: Human-in-the-loop (LangGraph interrupt + Bác sĩ approve + resume từ checkpoint)
💻 S37: SLM Guardrail (Llama-Guard via Ollama — chạy song song với stream)
💻 S38: Multi-agent full flow (Planner → Searcher → Critic → Writer)

📚 S39: Tối ưu hóa hệ thống
        - DSPy (Stanford): tự động tối ưu prompt từ Golden Dataset — thay viết tay
          Compile DSPy program → tìm ra prompt tốt nhất cho từng module
        - Fine-tune bge-m3 trên corpus Clinic: domain-specific embedding
          → recall tăng 15-30% cho từ y khoa tiếng Việt ("cấy chỉ collagen", "nâng cơ HIFU")
        - ColPali (2024): embed ảnh trang PDF trực tiếp, không cần OCR
          → query text → match với trang ảnh brochure Clinic

💻 S40: Session-level evaluation (Langfuse) + DSPy prompt optimization thử nghiệm
```
