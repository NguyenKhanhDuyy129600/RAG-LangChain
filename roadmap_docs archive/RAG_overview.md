Chào bạn, tôi rất thích cách bạn đặt vấn đề. Khi bạn đã có nền tảng về overview, chúng ta sẽ bỏ qua những định nghĩa bề nổi để đi thẳng vào **Deep-Dive Architecture Breakdown**.

Dưới đây là bức tranh toàn cảnh từ thấp đến cao, được phân tích sâu dựa trên các trục: **Core Pipeline (Các kỹ thuật đặc trưng), Kiểm soát Hallucination, Quản lý trạng thái/Điều phối (Orchestration & Governance), và Phương pháp Đo lường/Giám sát (Evaluation & Observability)**.

---

## Cấp độ 1: Naive RAG (The Baseline)

Cấp độ sơ khai nhất, vận hành hoàn toàn theo cơ chế tuyến tính, không đồng bộ và không có cơ chế phản hồi.

```
[Document] ──> [Basic Parsing] ──> [Fixed-size Chunking] ──> [Bi-Encoder Embedding] ──> [Vector DB] ──> [LLM Generation]

```

### 1.1 Các kỹ thuật đặc trưng (Core Pipeline)

#### **A. Data Ingestion & Parsing (Tầng 1: Bóc tách dữ liệu)**
* **Basic Parsing:** Sử dụng các thư viện truyền thống (`PyPDF2`, `pdfplumber`, `python-docx`) để đọc đơn giản từ các file PDF, DOCX, TXT.
  * ⚠️ **Hạn chế:** Cách tiếp cận này thường vỡ nát cấu trúc hình học của bảng biểu và hình ảnh.
  * **Phù hợp với:** Văn bản thuần đơn giản (plain text documents).

#### **B. ETL & Data Cleaning (Tầng 2: Làm sạch dữ liệu)**
* **Boilerplate Removal:** Xóa các footer, header lặp lại (Tên công ty, số trang, tên tài liệu mật).
* **Basic Text Normalization:** Loại bỏ khoảng trắng thừa, dấu câu không cần thiết.

#### **C. Fixed-size Chunking (Tầng 3: Chia nhỏ dữ liệu)**
* **Cơ chế:** Chia nhỏ văn bản theo số lượng ký tự cố định (ví dụ: `chunk_size=512`, `chunk_overlap=50`).
* **Lợi ích:** Đơn giản, nhanh chóng triển khai.
* **Nhược điểm:** Có thể cắt đứt câu ở giữa, làm mất ngữ cảnh.

#### **D. Dense Retrieval via Bi-Encoders (Tầng 4: Vector Search)**
* Sử dụng mô hình nhúng (Embedding Models như `text-embedding-3-small`) mã hóa Query và Chunks độc lập thành các Vector, sau đó tính toán khoảng cách bằng *Cosine Similarity* hoặc *Dot Product*.

#### **E. Lựa chọn Embedding Model (Quyết định nền tảng — FinOps từ Ngày 0)**

> 💡 *Đây là quyết định kiến trúc đầu tiên và khó đảo ngược nhất: đổi embedding model = phải re-index lại toàn bộ Vector DB.*

| Model | Provider | Dimensions | Cost / 1M Tokens | Điểm mạnh | Điểm yếu |
| --- | --- | --- | --- | --- | --- |
| `text-embedding-3-small` | OpenAI | 1536 | **$0.02** | Rất rẻ, hỗ trợ Matryoshka (cắt xuống 512 dim ít mất chính xác) | Phụ thuộc Cloud API, rủi ro Data Privacy |
| `text-embedding-3-large` | OpenAI | 3072 | **$0.13** | Lập luận không gian mạnh, xử lý đa ngành (Y tế, Pháp lý) sâu | Đắt gấp 6.5×, Index DB tăng gấp đôi |
| `bge-m3` | BAAI (OpenSource) | 1024 | **$0.00** (On-prem) | Multi-Lingual, Multi-Function (Dense+Sparse+Multi-vector) | Cần GPU tự host, tốn quản trị |
| `cohere-embed-multilingual-v3.0` | Cohere | 1024 | **$0.10** | Tối ưu mạnh cho tiếng Việt, hỗ trợ Compression Tokens | Context window ngắn hơn (5k vs 8k) |

* **Nguyên tắc chọn:** Bắt đầu với `text-embedding-3-small` (rẻ + đủ tốt) → nâng cấp lên `large` hoặc `bge-m3` chỉ khi đo lường (Eval) cho thấy chất lượng Retrieval không đạt.

### 1.2 Kiểm soát Hallucination

* **Cơ chế:** Phụ thuộc hoàn toàn vào System Prompt (ví dụ: *"Chỉ trả lời dựa vào context, nếu không có hãy nói tôi không biết"*).
* **Kiểu Hallucination đặc trưng:** **Context Ingestion Hallucination**. LLM tự "bịa" thêm thông tin do các chunk bị cắt đứt đoạn, mất ngữ cảnh của câu trước/câu sau, dẫn đến việc LLM tự suy diễn để lấp đầy khoảng trống thông tin.

### 1.3 Quản lý & Điều phối (Orchestration & Governance)

* **Framework:** Thường dùng wrapper cơ bản như `OpenAI API` thuần hoặc mã nguồn tự viết (Hardcoded scripts).
* **Kiểm soát AI:** Gần như bằng không. Dòng dữ liệu đi một chiều, không thể can thiệp vào giữa quy trình.

### 1.4 Giám sát & Đo lường (Observability & Eval)

* **Phương pháp:** Đánh giá thủ công (Eyeballing) bằng cách đọc thử một vài output.
* **Kỹ thuật:** Hoàn toàn là kiểm thử hộp đen (Black-box testing) ở tầng cuối cùng. Không tracking được luồng đi của dữ liệu.

---

## Cấp độ 2: Advanced RAG (Optimization & Re-ranking)

Cấp độ này tập trung tối ưu hóa hai pha: **Trước khi tìm kiếm (Pre-retrieval)** và **Sau khi tìm kiếm (Post-retrieval)** để làm sạch dữ liệu đầu vào cho LLM.

### 2.1 Các kỹ thuật mới áp dụng (Delta over Naive)

#### **A. Advanced Data Ingestion (Nâng cấp quy trình nhập dữ liệu)**

**Parsing nâng cao cho dữ liệu phức tạp:**
* **Vision-based Layout Analysis (Xử lý Bảng biểu & Hình ảnh):**
  * Sử dụng các mô hình AI nhận diện bố cục trực quan: **LayoutLMv3**, **Microsoft Table Transformer**, hoặc dịch vụ **Unstructured.io**, **LlamaParse**, **MinerU**.
  * **Cơ chế:** Mô hình quét trang dưới dạng ảnh để phân vùng: Tiêu đề (Heading), Đoạn văn (Narrative), Bảng (Table).
  * **Kết quả:** Bảng biểu được trích xuất thành **HTML Table** hoặc **Markdown Table** giữ nguyên cấu trúc.

* **Multimodal Parsing (Sơ đồ & Hình ảnh):**
  * Sử dụng VLM (Vision Language Model): **Nougat** (Meta - tối ưu công thức/đồ thị) hoặc **GPT-4o / Claude 3.5 Sonnet**.
  * **Cơ chế:** Cô lập ảnh/sơ đồ, gửi qua VLM với prompt: *"Giải nghĩa sơ đồ này thành văn bản mô tả tuần tự từng bước"*.
  * **Kết quả:** Đoạn mô tả ngữ nghĩa được inject bên cạnh vị trí ảnh gốc → Vector Search có thể tìm được nội dung hình ảnh.

**ETL & Data Cleaning nâng cao:**
* **Boilerplate Removal:** Loại bỏ footer, header lặp lại bằng Text Density hoặc Regex.
* **Acronym & Terminology Resolution:** Chạy qua bộ Glossary của doanh nghiệp để mở rộng từ viết tắt (ví dụ: `ĐBCL → Đảm bảo chất lượng`).
* **Markdown Standardization:** Chuẩn hóa toàn bộ output về định dạng **Markdown** với thẻ phân cấp `#`, `##`, `###`.

#### **B. Advanced Chunking Strategies (Chiến lược chia nhỏ dữ liệu)**

* **Markdown Header Chunking (Cắt theo phân cấp tiêu đề):**
  * Ngắt đoạn dựa theo cấu trúc Markdown (`#`, `##`).
  * Toàn bộ nội dung dưới mục `### 1.2 Quy trình giải ngân` được gom trọn vẹn → bảo tồn ngữ cảnh.

* **Semantic Chunking (Cắt theo ngữ nghĩa):**
  * Sử dụng Embedding Model để tính khoảng cách ngữ nghĩa liên tục giữa các câu.
  * Khi khoảng cách vượt ngưỡng (chủ đề chuyển), tự động ngắt chunk tại đó.

* **Metadata Enrichment (Làm giàu siêu dữ liệu):**
  * Mỗi chunk tự động được inject thêm thông tin cấu trúc:
  ```markdown
  ---
  Document_Name: Bao_cao_tai_chinh_2025.pdf
  Department: Phong_Ke_Toan
  Effective_Date: 2025-12-31
  Parent_Section: Doanh thu thuần Quý 4
  ---
  [Nội dung chunk...]
  ```
  * Metadata này giúp tối ưu hóa pha Retrieval (lọc theo Department, Date, v.v.).

* **Parent-Child / Auto-Merging Retrieval:**
  * Lưu trữ các chunk nhỏ (Child - để search chính xác) nhưng khi lấy ra thì tự động gộp thành chunk lớn (Parent - để có đủ ngữ cảnh).
  * Hierarchical Node Parsing: Tổ chức dữ liệu theo dạng cây thư mục cấu trúc.

#### **C. Query Transformation & Expansion (Nâng cao công giai Truy vấn)**
* **HyDE (Hypothetical Document Embeddings):** Dùng LLM tạo ra một câu trả lời giả định trước, sau đó lấy vector của nó để search (giải quyết lệch pha từ vựng).
* **Sub-Query Decomposition:** Bẻ gãy câu hỏi phức tạp thành các câu hỏi đơn lẻ.


* **Hybrid Search:** Kết hợp *Dense Retrieval* (Vector) và *Sparse Retrieval* (BM25 Keyword Search) thông qua thuật toán **RRF (Reciprocal Rank Fusion)**.
* **Cross-Encoder Re-ranking:** Dùng các mô hình Re-ranker chuyên dụng (như **Cohere Rerank**, **BGE-Reranker**). Cross-Encoder sẽ tính toán độ tương đồng đồng thời giữa cặp `(Query, Chunk)`, cho độ chính xác cao hơn hàng chục lần so với Bi-Encoder của Vector DB.

### 2.2 Kiểm soát Hallucination

* **Cơ chế:** Giảm nhiễu Context (Context Noise reduction).
* **Giải quyết:** Loại bỏ hiện tượng "Lost in the Middle" (LLM bị bỏ sót thông tin nếu context quá dài và thông tin quan trọng nằm ở giữa). Re-ranker sẽ đẩy các chunk có điểm số cao nhất lên sát đầu context window, ép LLM phải chú ý.

### 2.3 Quản lý & Điều phối (Orchestration & Governance)

* **Framework:** Khởi đầu của **LangChain** hoặc **LlamaIndex** (sử dụng các Module Retriever và Post-Processor có sẵn).
* **Kiểm soát AI:** Bắt đầu có sự can thiệp cứng vào luồng đi của Context bằng các thuật toán nén Prompt (Prompt Compression / LLMLingua) để cắt bỏ các từ thừa, từ nối trong chunk trước khi đưa vào LLM.

### 2.4 Giám sát & Đo lường (Observability & Eval)

* **Kỹ thuật:**
* **LLM-as-a-Judge (Offline Eval):** Sử dụng các framework như **Ragas** hoặc **TruLens**. Hệ thống dùng một LLM mạnh hơn (GPT-4o) để chấm điểm dựa trên 3 chỉ số cốt lõi:
1. *Faithfulness* (Độ trung thực: Câu trả lời có nằm trong context không?).
2. *Answer Relevance* (Độ liên quan của câu trả lời với câu hỏi).
3. *Context Precision* (Reranker có đưa thông tin đúng lên đầu không?).


* **Citations Checking:** Ép LLM sinh output kèm theo ID nguồn (ví dụ: `[Doc-1]`), sau đó dùng regex hoặc code để verify lại xem ID đó có thực sự tồn tại trong danh sách chunk đã ném vào hay không.

* **Golden Dataset (Bộ câu hỏi chuẩn để đo lường tự động):** Thay vì "nhìn thử vài câu" (Eyeballing), xây dựng một bộ QA chuẩn để chạy Eval lặp lại.
  ```
  [Tài liệu gốc] ──> [LLM sinh tự động QA Pairs] ──> [SME hậu kiểm] ──> [Golden Dataset 500-1000 câu]
                                                                              │
  [Hệ thống RAG mới] ──> [Chạy qua Golden Dataset] ──> [Ragas Metrics] ──> [Alert nếu điểm sụt]
  ```
  * **Quy trình:** (1) Trích 15-20% tài liệu thực tế → (2) Dùng GPT-4o sinh `Question` + `Ground Truth` + `Expected Metadata Filters` cho mỗi chunk → (3) SME lọc bỏ câu mập mờ, chốt 500-1000 Golden Pairs.
  * **Tích hợp CI/CD:** Mỗi khi đổi chunking/prompt/`top_k`, Github Actions tự chạy toàn bộ Golden Dataset. **Chặn Deploy nếu Faithfulness < 0.85** (Hard Guardrail).

### 2.5 Triển khai thực tế (Reference Implementation): LangChain + Chroma + Cohere

> 🎯 *Đây là code chuẩn Production của Advanced RAG — anchor để bạn deep-dive: Async (giảm latency), Metadata Filtering (phân quyền), Cohere Rerank, Pydantic output, Langfuse tracing.*

```python
import os, asyncio
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_cohere import CohereRerank
from langfuse.callback import CallbackHandler

# Tracing toàn vòng đời request qua Langfuse
langfuse_handler = CallbackHandler(public_key="pk-lf-...", secret_key="sk-lf-...", host="https://cloud.langfuse.com")

# Ép LLM trả về đúng Schema bằng Pydantic (chống Hallucination cấu trúc)
class ShardedRAGOutput(BaseModel):
    answer: str = Field(description="Câu trả lời dựa trên context được cung cấp.")
    citations: List[int] = Field(description="Danh sách chunk_id nguồn được dùng.")
    confidence_score: float = Field(description="Độ tự tin 0.0 - 1.0 dựa trên bằng chứng.")

class ProductionRAGPipeline:
    def __init__(self, collection_name: str = "enterprise_docs"):
        self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")  # tối ưu chi phí
        self.vector_store = Chroma(collection_name=collection_name, embedding_function=self.embeddings, persist_directory="./chroma_db")
        self.reranker = CohereRerank(model="rerank-multilingual-v3.0", top_n=3)  # Cross-Encoder
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.0)
        self.parser = JsonOutputParser(pydantic_object=ShardedRAGOutput)

    async def aget_relevant_documents(self, query: str, user_role: str, tenant_id: str) -> List[Document]:
        # Bộ lọc cứng ở tầng DB → chống Data Leakage giữa phòng ban/khách hàng (Multi-tenancy)
        metadata_filter = {"$and": [
            {"tenant_id": {"$eq": tenant_id}},
            {"required_role": {"$in": ["public", user_role]}}
        ]}
        retriever = self.vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 15, "filter": metadata_filter})
        # await: giải phóng Event Loop trong lúc chờ I/O của Vector DB
        return await retriever.aget_relevant_documents(query, callbacks=[langfuse_handler])

    async def arun_pipeline(self, query: str, user_role: str, tenant_id: str) -> Dict[str, Any]:
        base_docs = await self.aget_relevant_documents(query, user_role, tenant_id)
        if not base_docs:
            return {"answer": "Không tìm thấy tài liệu phù hợp quyền truy cập.", "citations": [], "confidence_score": 0.0}

        # Post-retrieval: Rerank đổi Vector Similarity → Semantic Relevance thực tế
        reranked_docs = self.reranker.compress_documents(documents=base_docs, query=query, callbacks=[langfuse_handler])

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Trả lời CHỈ dựa trên CONTEXT. Nếu thiếu thông tin → answer='KHÔNG_ĐỦ_THÔNG_TIN', confidence_score=0.0. "
             "Tuân thủ nghiêm ngặt JSON.\n\nCONTEXT:\n{context}\n\n{format_instructions}"),
            ("human", "{query}")
        ])
        context_str = "\n\n".join([f"[Chunk ID: {d.metadata.get('chunk_id')}]\n{d.page_content}" for d in reranked_docs])
        chain = prompt | self.llm | self.parser

        try:
            output = await chain.ainvoke(
                {"context": context_str, "query": query, "format_instructions": self.parser.get_format_instructions()},
                config={"callbacks": [langfuse_handler]})
            # Hard-rule Validation: loại bỏ citation LLM bịa ra không có trong chunk thực
            valid_ids = {int(d.metadata.get('chunk_id')) for d in reranked_docs if d.metadata.get('chunk_id') is not None}
            output['citations'] = [c for c in output.get('citations', []) if c in valid_ids]
            return output
        except Exception as e:
            return {"error": str(e), "fallback_triggered": True}  # xử lý chi tiết ở Level 3
```

### 2.6 Tối ưu Vector Database (FinOps Hạ tầng)

Khi corpus lên tới hàng triệu trang, cấu trúc Index trở thành điểm thắt nút về RAM và chi phí.

* **HNSW vs IVF Index:** HNSW cho tốc độ $O(\log N)$ và Recall cao, nhưng ngốn RAM khổng lồ vì giữ toàn bộ đồ thị trong bộ nhớ.
  $$\text{RAM (Bytes)} \approx \text{Số Vectors} \times (\text{Dimensions} \times 4 + M \times 8)$$
  *(M = số liên kết tối đa mỗi node, thường 16-64).*
* **Quantization (Giảm 75% RAM):** Áp dụng **Scalar Quantization (SQ8)** ép `Float32` (4 bytes) → `Int8` (1 byte). Giảm tới 75% RAM, chỉ mất < 1% độ chính xác Retrieval.

### 2.7 FinOps: Token Budgeting & Caching

* **Token Budgeting (Phân bổ ngân sách context):** Lỗi phổ biến nhất là nhồi tối đa chunk vào context window chỉ vì model hỗ trợ 128k-200k tokens → tăng chi phí tuyến tính + phá hủy độ chính xác. Ngân sách lý tưởng/request (`gpt-4o`):
  * System Prompt + Output Schema: **~1,500 tokens**
  * User Query + Chat History: **~2,000 tokens** (giới hạn 5 lượt gần nhất bằng WindowBuffer)
  * RAG Context (3-5 chunks sau Rerank): **~4,000-6,000 tokens**
  * Output generation: **~1,000 tokens**
  * **Tổng ≤ 10,500 tokens/request**
* **Prompt Caching (Hạ tầng):** Đặt phần tĩnh (System Prompt, quy định) lên đầu prompt → giảm tới **50% chi phí LLM** và TTFT nhanh gấp 2× cho phần trùng lặp.
* **Semantic Caching (Ứng dụng):** Dùng **GPTCache / Redis** làm lớp đệm. Nếu câu hỏi mới có độ tương đồng > 0.95 với câu cũ → trả lời ngay từ cache, **không gọi Vector DB/LLM**, latency < 50ms, chi phí = 0.

---

## Cấp độ 3: Modular RAG (Composable & Specialized Pipelines)

Vượt qua giới hạn tuyến tính. Hệ thống lúc này tách biệt hoàn toàn thành các dịch vụ/mô-đun (Microservices-like) có khả năng định tuyến (Routing) linh hoạt.

```
               ┌──> Mô-đun 1: Vector Search ──────────────┐
[Document] ──> [Multi-source Ingestion] ──> [Router] ──> Mô-đun 2: GraphRAG ────┼──> [Merge/Rerank] ──> [LLM]
               └──> Mô-đun 3: SQL Database (Structured) ──┘

```

### 3.1 Các kỹ thuật mới áp dụng (Delta over Advanced)

#### **A. Multi-source Data Ingestion (Nhập dữ liệu từ nhiều nguồn)**

* **Structured Data Extraction (Trích xuất dữ liệu cấu trúc):**
  * Xử lý riêng biệt các nguồn dữ liệu khác nhau:
    * **Semi-structured (JSON, XML):** Parse trực tiếp, giữ nguyên schema.
    * **SQL Databases:** Query trực tiếp, trích xuất các bảng quan trọng.
    * **APIs:** Tích hợp connector để pull dữ liệu real-time từ các hệ thống ngoài.

* **Document Type-aware Parsing:**
  * Mỗi loại tài liệu (PDF báo cáo, Contract, Email, v.v.) có quy trình Parsing riêng biệt được tối ưu cho cấu trúc của nó.
  * Sử dụng Classifier để tự động phát hiện loại tài liệu → route tới Parsing Pipeline phù hợp.

#### **B. Semantic Routing & Multi-modal Retrieval (Định tuyến thông minh)**

* **Semantic Routing:** Sử dụng LLM hoặc Classifier để quyết định:
  * Câu hỏi về quan hệ thực thể → route tới **GraphRAG**.
  * Câu hỏi về số liệu kế toán → route tới **SQL Database**.
  * Câu hỏi lịch sử/timeline → route tới **Vector Search**.

* **GraphRAG (Knowledge Graph RAG):**
  * Trích xuất Entities (Tên người, công ty, sản phẩm) và Relations (quản lý, sở hữu, liên kết) từ tài liệu.
  * Xây dựng đồ thị thông tin → giải quyết các câu hỏi dạng Global Query (ví dụ: *"Tóm tắt xu hướng chính"*).

* **Rewrite-Retrieve-Read Pipeline:** Thay đổi thứ tự xử lý (không chỉ tuyến tính từ trái qua phải).

### 3.2 Kiểm soát Hallucination

* **Cơ chế:** Xác thực chéo đa nguồn (Cross-source Validation).
* **Giải quyết:** Giảm thiểu tối đa loại Hallucination do "thiếu dữ liệu cấu trúc". Do kết hợp được cả Graph dữ liệu lẫn SQL, LLM không phải tự suy diễn thực thể hay tính toán các con số tổng hợp, triệt tiêu việc sai lệch số liệu logic.

### 3.3 Quản lý & Điều phối (Orchestration & Governance)

* **Hệ thống quản lý (LLMOps & Observability):** Bắt đầu tích hợp bắt buộc các nền tảng **Langfuse, LangSmith, Arize AI**, hoặc **Galileo**.
* **Kiểm soát AI:** Lúc này bạn có thể can thiệp vào từng node trong sơ đồ cây. Ví dụ: Bạn cấu hình riêng một chốt chặn kiểm soát chi phí (Token limit) tại mô-đun SQL, hoặc chốt chặn an toàn (Guardrails như **NeMo Guardrails**) ở đầu ra của mô-đun Rewrite.

### 3.4 Giám sát & Đo lường (Observability & Eval)

* **Tracinig sâu (Distributed Tracing):** Trong Langfuse/Langsmith, bạn không nhìn một cục tổng thể nữa. Bạn sẽ trace được: *Query mất bao nhiêu ms để Route $\rightarrow$ GraphRAG chạy mất bao nhiêu Token $\rightarrow$ Tổng chi phí của request này là bao nhiêu*.
* **Programmatic Guardrails:** Kiểm tra cấu trúc output (ví dụ: Dùng **Pydantic Output Parser** hoặc **Instructor** để ép LLM trả về đúng schema JSON chứa trường `source_citations: List[str]`). Nếu sai schema, hệ thống tự động loại bỏ hoặc retry tự động.

### 3.5 Bảo mật & Data Governance (Security cấp Doanh nghiệp)

Khi hệ thống tách thành nhiều module và phục vụ đa phòng ban/khách hàng (Multi-tenancy), bảo mật phải xử lý ngay tại tầng Code và Ingestion.

* **PII Redaction Engine (xử lý tại tầng Ingestion):** Trước khi Embedding, văn bản phải đi qua bộ lọc xóa/mã hóa thông tin định danh (Số căn cước, Thẻ tín dụng, SĐT). Chạy **local** (không gửi data ra ngoài).
  ```python
  from presidio_analyzer import AnalyzerEngine
  from presidio_anonymizer import AnonymizerEngine
  analyzer, anonymizer = AnalyzerEngine(), AnonymizerEngine()

  def secure_process_text(raw_text: str) -> str:
      results = analyzer.analyze(text=raw_text, language="en")  # phát hiện PII
      return anonymizer.anonymize(text=raw_text, analyzer_results=results).text  # thay bằng <PHONE_NUMBER>...
  ```
* **Data Access Control (ACL) 2 vòng:**
  * **Vòng ngoài (Metadata Isolation):** Mỗi chunk gắn `tenant_id`, `department_allowed`, `security_level` (level_1: Nhân viên → level_3: Ban giám đốc).
  * **Vòng trong (Execution Guard):** Giải mã JWT của User → ép bộ lọc quyền vào query gửi tới Chroma. Tài liệu gần ngữ nghĩa nhưng User không có quyền → Vector DB bỏ qua hoàn toàn node đó, triệt tiêu **Information Privilege Escalation**.

### 3.6 Error Handling & Graceful Degradation (Fault Tolerance)

Trên Production, API Timeout / sập Vector DB / Rate Limit (`HTTP 429`) xảy ra liên tục. Có nhiều module = phải có cơ chế hạ cấp mượt mà giữa chúng.

* **Exponential Backoff:** Gọi API lỗi → thử lại sau $T, 2T, 4T$ giây + Jitter (nhiễu ngẫu nhiên) để tránh dồn dập tấn công ngược hệ thống đối tác.
* **Circuit Breaker (Cầu chì):** Nếu tỷ lệ lỗi từ Vector DB > 15% trong 1 phút → cầu chì "Mở", request mới bypass DB và kích hoạt Fallback, tránh sập dây chuyền.
* **Thang Suy thoái tính năng (Graceful Degradation Ladder):**
  ```
  Mức 1 (Normal):      Hybrid Search + Cohere Rerank + GPT-4o
  Mức 2 (Reranker down): Bỏ Rerank → lấy thẳng Top 3 từ Chroma vào LLM
  Mức 3 (Vector DB down): Chuyển sang Full-text search trên PostgreSQL/MySQL
  Mức 4 (Total outage):   Trả thông báo tĩnh + FAQ local (KHÔNG quăng Error 500 raw lên UI)
  ```

---

## Cấp độ 4: Agentic RAG (Autonomous & Self-Reflective Agents)

Cấp độ cao nhất hiện tại. Không còn là một Pipeline cố định, mà là một **Vòng lặp Phản biện và Tư duy (Reasoning Loop)** do AI Agent tự làm chủ thông qua việc sử dụng công cụ (Tools).

```
         ┌──────────────────── Vòng lặp phản biện ────────────────┐
         ▼                                                        │
[Yêu cầu] ──> [Agent Planner] ──> [Adaptive Ingestion] ──> [Gọi Tool Tìm kiếm] ──> [Self-Reflect] ──> [Output]

```

### 4.1 Các kỹ thuật mới áp dụng (Delta over Modular)

#### **A. Adaptive & Dynamic Data Ingestion (Nhập dữ liệu thích ứng)**

* **Real-time Document Type Detection & Adaptive Parsing:**
  * Agent tự động phát hiện loại tài liệu mới (ví dụ: Legal Contract, Medical Report, Financial Statement).
  * Dựa vào loại tài liệu, kích hoạt Parsing Pipeline tối ưu cho loại đó.
  * Ví dụ: Contract → trích xuất Parties, Obligations, Dates; Medical Report → trích xuất Diagnosis, Treatment, Test Results.

* **Dynamic Metadata Extraction & Enrichment:**
  * Không chỉ inject metadata cố định, Agent tạo ra metadata **thích ứng** dựa trên nội dung:
    * Tự động phát hiện và gắn tag như: `{risk_level: "HIGH", compliance_required: true, source_reliability: 0.95}`.
    * Metadata động này sau đó được sử dụng trong Retrieval để lọc/rank các chunk quan trọng.

#### **B. Multi-Agent Coordination & Tool-based Retrieval (Phối hợp đa Agent)**

* **Specialized Agent Team:**
  * **Searcher Agent:** Chuyên đi lấy data từ nhiều nguồn (Vector DB, SQL, Graph, Web).
  * **Critic Agent:** Chuyên bắt lỗi, validate tính chính xác của dữ liệu trả về.
  * **Writer Agent:** Chuyên viết output cuối cùng.
  * **Ingestion Monitor Agent:** Giám sát chất lượng và freshness của dữ liệu nhập vào.

* **Self-RAG / Corrective RAG (CRAG):**
  * Hệ thống tự đánh giá chất lượng tài liệu lấy về (Confidence Score).
  * Nếu dưới ngưỡng → Agent tự kích hoạt **Web Search Tool** (Tavily AI, Google Search) để lấy dữ liệu real-time bổ sung.
  * Nếu dữ liệu cũ → Agent kích hoạt **Re-ingestion Tool** để refresh từ nguồn gốc.

* **Plan-And-Solve / ReAct Framework:**
  * Agent tự lên kế hoạch: *"Bước 1: Tìm các document liên quan → Bước 2: Kiểm tra metadata để filter theo criteria → Bước 3: Đối chiếu kết quả với SQL database"*.

### 4.2 Kiểm soát Hallucination

* **Cơ chế:** Tự sửa lỗi thông qua vòng lặp (Self-Correction Loop).
* **Giải quyết:** Triệt tiêu loại Hallucination cứng đầu nhất: **Logical Fallacy & Over-reliance**. Nếu LLM sinh ra một câu không có bằng chứng trong Context, mô hình **LLM-as-a-judge nội bộ** (như cấu trúc Self-RAG) sẽ chấm điểm `Is_Supported = False` và ép Agent phải quay lại bước Retrieval để tìm dữ liệu chứng minh, hoặc sửa lại câu nói đó trước khi trả về Client.

### 4.3 Quản lý & Điều phối (Orchestration & Governance)

* **Framework:** Chuyển dịch hoàn toàn sang kiến trúc đồ thị trạng thái như **LangGraph** hoặc **CrewAI / Autogen**.
* **Kiểm soát AI:** Sử dụng cơ chế **Human-in-the-loop (HITL)**. Tại các bước nhạy cảm (ví dụ: Agent quyết định gọi Tool xóa dữ liệu hoặc Tool truy cập dữ liệu bảo mật cao), LangGraph sẽ dừng luồng chạy, đẩy một Signal lên dashboard quản trị (như Langfuse), chờ con người bấm "Approve" thì mới chạy tiếp.

### 4.4 Giám sát & Đo lường (Observability & Eval)

* **Production Monitoring & Guardrails trong runtime:**
* Sử dụng các mô hình SLM (Small Language Model) chuyên dụng chạy song song (như Luna-2 của Galileo hoặc Llama-Guard) để quét Real-time Output ngay khi đang streaming. Nếu phát hiện điểm số Hallucination vượt ngưỡng, hệ thống lập tức ngắt chuỗi streaming và chuyển sang chế độ Refusal Fallback.


* **Session-level Evaluation:** Ở cấp độ này, việc đánh giá một câu đơn lẻ không còn ý nghĩa. Langfuse sẽ tracking theo **Session (Phiên làm việc)** để đánh giá: *Hành trình tư duy của Agent có bị lặp vô tận (Infinite Loop) không? Agent có chọn đúng Tool cho câu hỏi khó không?*

---

## Tổng kết ma trận dịch chuyển công nghệ

| Tiêu chí | Cấp độ 1: Naive | Cấp độ 2: Advanced | Cấp độ 3: Modular | Cấp độ 4: Agentic |
| --- | --- | --- | --- | --- |
| **Data Ingestion** | Basic Parsing (PDF/DOCX) | Advanced Parsing (Tables, Images, VLM) + Metadata Enrichment | Multi-source + Document Type-aware | Adaptive Parsing + Dynamic Metadata |
| **Chunking Strategy** | Fixed-size | Semantic + Markdown Header + Parent-Child | Hierarchical + Multi-modal | Adaptive per Document Type |
| **Bản chất luồng đi** | Tuyến tính đơn giản | Tuyến tính tối ưu hóa | Định tuyến có điều kiện | Vòng lặp tự quyết (Loop) |
| **Hạ tầng chính** | Vector DB | Vector DB + Reranker (Cohere) | Vector + Graph + SQL + Router | LangGraph + Tools + Multi-Agent + Adaptive Ingestion |
| **Cơ chế chống sai số** | Ép bằng System Prompt | Sắp xếp lại Context bằng thuật toán | Đảm bảo đúng nguồn dữ liệu cấu trúc | Tự phản biện + Re-ingestion nếu cần |
| **Công cụ giám sát** | Không có (Eyeballing) | Ragas (Offline Eval) | Langfuse / LangSmith (Tracing) | Galileo / Real-time SLM Guardrails + Data Quality Monitoring |

Góc nhìn này giúp bạn định vị rõ: Nếu dự án đòi hỏi **độ chính xác tuyệt đối về logic và dữ liệu chứng minh (Zero-hallucination)**, bạn bắt buộc phải kiến trúc hệ thống từ mức **Modular trở lên**, kết hợp kiểm soát chặt chẽ bằng đồ thị trạng thái (LangGraph) và giám sát chặt chẽ luồng đi bằng Langfuse chứ không thể phó mặc cho năng lượng tự thân của mô hình LLM.

---

# 📎 PHỤ LỤC (Kiến thức xuyên cấp độ)

> Các mục dưới đây không thuộc riêng một cấp độ nào mà áp dụng khi bạn *dịch chuyển* giữa các cấp độ.

## Phụ lục A: Lộ trình Dịch chuyển (Migration Path Checklist)

### 🚀 Level 1 (Naive) → Level 2 (Advanced)
* [ ] **Data Cleansing:** Chuyển Chunking từ Fixed-size → Parent-Child Nodes.
* [ ] **Infrastructure:** Tích hợp Cross-Encoder (Cohere Rerank / tự host BGE-Reranker) vào Post-retrieval.
* [ ] **DB Optimization:** Thiết lập Hybrid Search (BM25 + Vector) + thuật toán RRF.
* [ ] **Evaluation Baseline:** Xây Golden Dataset ≥ 200 câu + tích hợp Ragas vào pipeline test.

### 🚀 Level 2 (Advanced) → Level 3 (Modular)
* [ ] **Architectural Refactoring:** Tách code tuyến tính thành các API Service độc lập (Retrieval / Generation / Routing Service).
* [ ] **Semantic Gate:** Triển khai Semantic Router (thư viện open-source hoặc SLM chuyên dụng) phân loại câu hỏi.
* [ ] **Knowledge Integration:** Xây pipeline trích xuất thực thể chạy thử GraphRAG song song với tài liệu liên kết chéo cao.
* [ ] **Enterprise LLMOps:** Cấu hình **Langfuse/LangSmith** trên Staging/Production để Distributed Tracing + giám sát token & chi phí.

## Phụ lục B: Anti-Patterns (Các bẫy thực chiến cần né)

* **Bẫy 1 — Quá phụ thuộc Context Window dài** *(liên quan Level 2)*
  * *Sai lầm:* Nhét 30-40 trang thô vào prompt vì nghĩ model đời mới xử lý hết.
  * *Hậu quả:* Latency hàng chục giây, token bùng nổ, "bão hòa thông tin" → bỏ sót chi tiết ở giữa.
  * *Giải pháp:* Giữ Context tài liệu < 8,000 tokens. Đầu tư mạnh vào Re-ranker thay vì bắt LLM đọc lướt.

* **Bẫy 2 — Ingestion Blindness (bỏ qua chuẩn hóa trước khi index)** *(liên quan Level 1-2)*
  * *Sai lầm:* Đọc PDF/Word thô đẩy thẳng qua Chunker.
  * *Hậu quả:* Vector DB đầy ký tự rác, bảng biểu vỡ nát → kết quả tìm kiếm toàn nhiễu.
  * *Giải pháp:* Pipeline Preprocessing nghiêm ngặt với **Unstructured.io / LlamaParse**, chuyển bảng → Markdown/HTML sạch trước khi Embedding.

* **Bẫy 3 — Synchronous Logging (ghi tracing đồng bộ)** *(liên quan Level 3)*
  * *Sai lầm:* Đẩy tracing lên Langfuse đồng bộ trong luồng chính của request.
  * *Hậu quả:* Khi Langfuse chậm → toàn hệ thống RAG nghẽn theo, latency tăng vô lý.
  * *Giải pháp:* Luôn dùng Async / Background Tasks biệt lập cho tracing — giám sát không bao giờ được ảnh hưởng hiệu năng Client.

## Phụ lục C: Case Study — Hệ thống Phân tích Báo cáo Tài chính

*Ráp nối toàn bộ lý thuyết (Level 3 + 4) vào một use-case thực tế.*

**Câu hỏi của chuyên viên:** *"So sánh biên lợi nhuận gộp Q2/2025 với cùng kỳ năm trước, và rủi ro pháp lý lớn nhất hiện tại là gì?"*

* **Ingestion:** File PDF → **LlamaParse** trích bảng cân đối kế toán → Markdown chuẩn. Áp dụng **Hierarchical Chunking** (bảng số liệu = Node cha, ghi chú = Node con).
* **Bước 1 (Routing):** Semantic Router nhận diện 2 ý định → chia 2 nhánh song song:
  * *Nhánh số liệu:* gọi Module **Text-to-SQL** + Metadata filter năm `2025`/`2024`, bóc 2 bảng biên lợi nhuận.
  * *Nhánh pháp lý:* gọi Module **GraphRAG** truy vấn nút `Rủi_ro_pháp_lý` liên kết điều khoản hợp đồng 2025.
* **Bước 2 (Synthesis):** Hai nguồn qua bộ lọc **ACL** → trộn → **Cohere Rerank** lấy 4 đoạn tốt nhất → ép vào Pydantic JSON.
* **Bước 3 (Monitoring):** Trong lúc LLM streaming, một SLM nền liên tục check **Faithfulness**. Đạt chuẩn → lưu trace vào **Langfuse** + hiển thị kết quả kèm link tới số trang gốc.