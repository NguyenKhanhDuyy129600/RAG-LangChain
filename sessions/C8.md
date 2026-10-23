# C8 — RESILIENCE + TRACING + COST · BRIEF (OPTIMIZED)

> **Đích:** Khi LLM, reranker hoặc vector DB lỗi, RAG Clinic **không treo, không leak dữ liệu, không bịa câu trả lời**; có trace để truy nguyên nguyên nhân/chi phí.
> **Trước:** C1–C2 API/services, C7 ACL, B3 eval. **Sau:** D1 agent graph.
> **Mức học:** DEEP-DIVE qua fault injection, dependency-aware fallback, observability và giải thích trade-off. **Không pass theo thời gian.**

## A. WHY LEARN — PRODUCTION REALITY

Một request có thể qua Chroma, Cohere rerank, OpenAI LLM, Redis. Nếu mỗi phụ thuộc fail theo cách riêng, một ladder cố định `full → bỏ rerank → cache → FAQ` là sai logic: **LLM down thì bỏ rerank vẫn cần chính LLM down**. Muốn reliability phải biết *thành phần nào lỗi* và *bậc thay thế có thực sự độc lập không*.

Một response HTTP thành công về mặt kỹ thuật chưa chắc có câu trả lời hợp lệ. Nếu không đủ bằng chứng, trả `unavailable` rõ ràng tốt hơn trả giá khám/phác đồ bịa. Không làm hỏng bảo mật C7 khi fallback.

## B. SAU C8 MÀY TỰ LÀM ĐƯỢC GÌ?

1. Phân loại lỗi **timeout / 429 / 5xx / lỗi input 4xx / lỗi authorization**; chỉ retry những lỗi transient cho phép, có max attempts, backoff + jitter, tôn trọng `Retry-After` nếu phù hợp.
2. Phân biệt **timeout mỗi call** với **end-to-end deadline**; 3 lần timeout 30 giây có thể vượt ngân sách request, nên tính tổng thời gian trước khi retry.
3. Dùng `tenacity` cho retry có điều kiện, `pybreaker` cho circuit breaker **theo dependency** (không gom mọi lỗi thành một breaker), hiểu closed/open/half-open.
4. Thiết kế fallback theo nguyên nhân: rerank down → bỏ rerank; LLM down → model khác **nếu độc lập, được cấp phép, đủ năng lực**; vector store down → có source đã xác thực thì mới trả lời, nếu không trả unavailable.
5. Có structured response: `status`, `answer`, `degraded`, `fallback_reason`, `request_id` (không lộ exception traceback); HTTP 503 khi không phục vụ được, không ép mọi lỗi thành 200.
6. Gắn Langfuse hoặc tracing SDK hiện có vào query path: request/correlation ID, spans mỗi dependency, tier/fallback, latency, token usage, model, prompt version và chi phí. **Không log raw PII, JWT, secrets hoặc context trái ACL**.
7. Tính **token cost**: ưu tiên usage nhà cung cấp trả về; nếu không có thì gắn nhãn **estimate** và ghi model/pricing version; phân biệt cost API với chi phí hạ tầng/local GPU.
8. Đọc các chỉ số latency median/P95 từ mẫu quan sát, hiểu **20 requests chỉ là demo**, không đủ để tuyên bố SLO production.

## C. CONNECTION MAP

```text
POST /v1/query (C1; principal được xác thực C7)
   → request_id + trace (Langfuse)
   → retrieval / rerank / LLM calls
       ├─ transient failure → retry/backoff trong deadline
       ├─ sustained failure → circuit breaker cho dependency đó
       └─ dependency-specific fallback (chỉ khi vẫn giữ quality + ACL)
   → response: ok | degraded | unavailable
   → spans: latency, model, token usage / estimated cost, failure reason
```

**Invariant:** Fallback vẫn phải tuân thủ **quyền truy cập, nguồn có thẩm quyền, độ mới dữ liệu và giới hạn chất lượng**; không dùng cache của tenant khác hoặc FAQ cũ như thể là câu trả lời hiện thời.

## D. ERROR MATRIX — KHÔNG THIẾT KẾ LADDER MÙ

| Dependency / lỗi | Chính sách gợi ý | Điều KHÔNG được làm |
|---|---|---|
| Reranker timeout / 5xx | Dùng retrieved candidates đã có nếu vẫn đủ relevance; đánh dấu degraded | Gọi lại reranker vô hạn |
| LLM chính 429 | Backoff / `Retry-After` + deadline; dùng LLM dự phòng nếu có thật và đúng policy | Bỏ rerank rồi gọi lại cùng LLM down |
| LLM chính 5xx/down | Model thứ hai độc lập (nếu đã tích hợp) hoặc unavailable | Fabricate answer từ cache không hợp lệ |
| Chroma down | Source khác **đã được xác minh**; nếu không 503/Unavailable | Đoán giá/SOP từ trí nhớ model |
| Redis cache down | Bỏ cache và đi pipeline chuẩn nếu các dependency khác còn | Coi mất cache = mất mọi câu trả lời |
| Auth/ACL fail | 401/403, không retry/fallback sang public | Lách ACL để “trả lời cho được” |
| SQL permissions fail | Dừng với lỗi quyền; không retry query có đặc quyền hơn | Tạo SQL role rộng hơn |

## E. MINIMUM TECHNICAL CORE

| Kỹ thuật | Cần hiểu và sử dụng | Test cốt lõi |
|---|---|---|
| Timeout & Deadline | HTTP client/SDK timeout vs thời gian tối đa request | Mock clock/exception, không `sleep(35)` thật |
| Retry | Predicate exception/status, max attempts, backoff, jitter | Fail transient 1 lần → succeed; 400 → không retry |
| Circuit breaker | Theo dependency; half-open probe | Breaker open → call kế tiếp không gọi dependency |
| Fallback | Dependency-aware, safe, không vượt quyền | Reranker hỏng → still grounded / LLM hỏng → không trả lời bịa |
| Langfuse | Span, correlation ID, exception, model usage | Một request tra được cả path và nguyên nhân |
| Cost/latency | Provider usage vs estimate, pricing version; P95 demo | Tổng từng call khớp log ledger, label estimate |

*Demo học — pseudocode ngắn để hiểu policy:*

```python
def answer_with_resilience(question, principal):
    docs = guarded_retrieve(question, principal)  # giữ ACL C7
    try:
        ranked = rerank_with_retry_and_breaker(docs, question)
    except TransientRerankFailure:
        ranked = docs  # CHỈ khi docs đã đủ điều kiện sử dụng

    try:
        return generate_with_retry_and_breaker(question, ranked)
    except RecoverableLLMFailure:
        if independent_backup_model_configured():
            return backup_generate(question, ranked)
        return unavailable_response()  # Không bịa câu trả lời
```

Tên hàm trong ví dụ là **interface minh họa**, không phải code sẵn có của repo. Áp dụng API thật theo version `tenacity`, `pybreaker`, `langfuse` đang pin.

## F. BUILD — THỨ TỰ TRIỂN KHAI

| Bước | Việc | Bằng chứng |
|---|---|---|
| 1 | Map dependencies RAG Clinic: Chroma, rerank, LLM, Redis; định nghĩa deadline & transient errors | Bảng dependency→policy |
| 2 | Bọc một call thực (LLM hoặc rerank) bằng retry có predicate | Mock transient success; permanent fail không bị retry |
| 3 | Breaker riêng cho một dependency; inject lỗi | Open → fail fast; half-open sau thời gian giả lập |
| 4 | Cài fallback rerank-down và LLM-down riêng | Hai lỗi kích hoạt hai lựa chọn khác nhau |
| 5 | Gắn structured response vào `/v1/query`; giữ C7 trên mọi đường | HTTP client nhận `degraded`/503 đúng |
| 6 | Gắn spans và request_id; phân biệt raw/estimated token cost | Tìm trace từ một request, không chứa PII |
| 7 | Chạy 3 fault scenarios + baseline latency/cost sample | Báo cáo tổng hợp + 3 traces liên kết |

## G. BẮT BUỘC TEST 3 FAILURE SCENARIOS

1. **Timeout:** inject exception timeout ngay trong mock; thử retry đúng số, hết deadline thì dừng; fallback phù hợp hoặc 503. **Không cần ngủ 35 giây.**
2. **Rate limit 429:** mock lỗi lặp liên tiếp; kiểm backoff, breaker, không phát sinh retry bão; subsequent request fail-fast khi breaker mở; không nuốt lỗi policy.
3. **Model 500/down:** ép generation chính lỗi kéo dài; nếu không có backup thật thì trả `unavailable` (không sinh đáp án từ chỗ không còn bằng chứng); nếu có backup mới trả `degraded` kèm nguồn.

**Thêm bảo mật:** cache đúng tenant, dataset version, access policy; câu trả lời cached từ bản giá cũ hoặc token phòng A không được cấp cho phòng B.

## H. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

**Trước:** dependency lỗi có thể trả raw exception hoặc treo. **Sau:** `/v1/query` có timeout/retry/breaker/fallback có điều kiện và trace quan sát được. Một lỗi được phát hiện thuộc dependency cụ thể, không chỉ thông báo “bot không chạy”.

**Definition of Done:** 3 fault injection tests pass + test 401/403 không rơi vào fallback; request ID tra được span; báo cáo một bảng gồm latency, status, fallback path và usage/cost hoặc `unknown/estimate` minh bạch; tích hợp trên đường HTTP của Clinic, không chỉ demo hàm riêng.

## I. WHAT NOT TO BUILD / BUILD LATER

Không prometheus/grafana full stack, không chaos platform, không multi-region, không cam kết P95≤3s nếu chưa có SLO và đủ mẫu; không yêu cầu cost API khớp billing ±5% vì pricing/cache/billing có thể khác. Nếu chỉ có một model, **đừng giả vờ có model backup**.

## J. PRODUCTION ANSWER — TỰ KIỂM

1. Reranker chết khác LLM chết ở fallback thế nào?
2. Retry 3 lần timeout 30s với deadline 20s có vấn đề gì?
3. Vì sao breaker cần phạm vi theo dependency và trạng thái half-open?
4. Langfuse trace chứng minh latency/cost thế nào, và điểm nào chỉ là estimate?
5. Làm sao tránh fallback từ cache trả dữ liệu sai tenant hoặc giá cũ?
