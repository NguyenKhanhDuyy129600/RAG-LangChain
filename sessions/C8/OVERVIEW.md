# C8 — Resilience + Tracing ⭐ · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: **Resilience + observability**. Trước: [`../C7/brief.md`](../C7/brief.md). Sau Phase D: [`../D1/brief.md`](../D1/brief.md).
> **Khóa D:** roadmap mở D sau C8.

## A. Big Picture

**Doanh nghiệp đang giải:** Cohere/OpenAI/Chroma chậm hoặc chết → bot không được **treo/crash**. Cần retry có kiểm soát, circuit breaker, **thang giảm cấp** (paid → local → cache/FAQ), và **Langfuse** để thấy latency/cost từng request.

**C8 nằm đâu:** sau API + security tối thiểu (C7). Trước agentic D1.

```
Request
  → ★ Langfuse span (cost/latency)
  → gọi tier hiện tại
       fail/timeout → tenacity retry
       lỗi lặp → pybreaker open
       → ★ degradation ladder xuống mức an toàn hơn
```

**Nếu không có C8:** một dependency paid down = cả demo chết; không biết request nào đốt tiền.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C8** | Pipeline gọi embed/rerank/LLM trực tiếp; lỗi nổi raw. |
| **Vấn đề** | Không backoff; không cắt vòng gọi khi service chết; không dashboard cost. |
| **C8 thêm** | `tenacity` + `pybreaker` + ladder + Langfuse SDK. |
| **Sau C8** | Hạ cấp có chủ đích + trace. Chưa multi-agent (D). |

```
TRƯỚC                      SAU C8
fail → 500 ngay            retry → breaker → ladder → vẫn trả lời kém hơn / FAQ
(print debug)              Langfuse: ms + $
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C8 |
|---|---|---|---|
| Vào | Request `/query` | Bọc trace | Không đổi ACL C7 |
| Retry | Exception tạm | tenacity backoff | Retry vô hạn |
| Breaker | Tỷ lệ fail | Mở mạch → fail fast / xuống ladder | Gọi tiếp khi đang open |
| Ladder | Mức 1…N | paid→local→cache/FAQ | Giấu lỗi bằng bịa |
| Ra | Answer + trace id | — | Không tự train model |

**Ba cơ chế — đừng gộp**

| Cơ chế | Việc |
|---|---|
| Retry (tenacity) | Lỗi **thoáng** |
| Breaker (pybreaker) | Lỗi **kéo dài** → ngừng đập service |
| Ladder | Đổi **chiến lược** kém hơn nhưng sống |

---

## D. Connection Map

| Liên hệ | Vì sao dính C8 |
|---|---|
| **C1/C2** | Bọc call trong API/container. |
| **C7** | Trace không thay auth; có thể log không chứa PII thô. |
| **B3** | Eval offline ≠ tracing online. |
| **D1+** | Agent càng cần breaker/trace — học nền ở C8. |

---

## E. Production Reality

**Phổ biến:** retry+jitter; breaker; bulkhead; graceful degradation; OpenTelemetry/Langfuse; alert P95/cost.

**C8 mức tối thiểu:** ba cơ chế + Langfuse gắn request. Đủ Pareto ops.

**Trade-off:** ladder thấp → UX kém hơn crash — chấp nhận có thông báo.

---

## F. Demo vs Production

| | Session C8 (demo) | Production |
|---|---|---|
| **Build** | tenacity + pybreaker + 3–4 bậc ladder + Langfuse | SLO alert, paging, sampling, multi-region |
| **Ladder mẫu** | full → bỏ rerank → local/cache → FAQ tĩnh | Theo dependency thật |
| **Cấm** | Retry vô hạn; coi có Langfuse = đã tối ưu model | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C8 | Học ở |
|---|---|
| Agent graph / interrupt | **D1 / D5** |
| Session-level eval | **D6** |
| Adaptive bypass retrieval | **D2** |

**Overengineer — đừng làm ở C8:** service mesh; chaos full platform; đổi toàn stack observability.

---

Đủ bức tranh → [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
