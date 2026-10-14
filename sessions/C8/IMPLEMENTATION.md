# C8 — Resilience + Tracing ⭐ · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md).
> Lib: `tenacity`, `pybreaker`, Langfuse SDK. Ladder: paid → local → cache/FAQ.
> Sau C8 mới mở Phase D ([`../D1/brief.md`](../D1/brief.md)) theo khóa roadmap.

## Mental model (kỹ thuật)

**Invariant:** Mọi call phụ thuộc ngoài (LLM/rerank/embed…) đi qua **retry có giới hạn**; khi fail kéo dài thì **breaker mở** và/hoặc **xuống bậc ladder**; mỗi request có **trace** cost/latency trên Langfuse.

```
with langfuse span:
  try tier_k (breaker-wrapped, tenacity)
  except / breaker open:
    k → k+1 trên ladder
  if hết bậc: FAQ + “hệ thống bận”
```

## Capability status (C8)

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
| Timeout 1 lần | Retry + backoff | Spam ngay lập tức |
| Service chết nhiều lần | Breaker open → ladder | Tiếp tục đập API |
| Rerank/paid down | Xuống mức không rerank / local | Trả 500 trắng |
| Cần biết $ và ms | Langfuse span | Chỉ print rải rác |

Lib: `tenacity`, `pybreaker`, `langfuse` (đúng API version đang pin).

---

## API (lib-call chuẩn)

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def call_paid_llm(...):
    ...
```

```python
import pybreaker

breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=60)

@breaker
def call_rerank(...):
    ...
```

```python
# Langfuse — bề mặt (đúng SDK đang dùng)
# from langfuse import Langfuse
# langfuse = Langfuse(...)
# trace/span quanh /query: ghi latency, model, usage/cost nếu có
```

Ladder (khung — user gắn hàm thật của repo):

| Mức | Hành vi gợi ý |
|---|---|
| 1 | Hybrid + rerank + LLM chính |
| 2 | Bỏ rerank / top-k vector thẳng |
| 3 | Local / cache semantic |
| 4 | FAQ tĩnh + thông báo bận |

- User viết: thứ tự bậc; điều kiện xuống bậc; không dump full production ladder.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | Bọc 1 call ngoài bằng tenacity | fail thoáng → success | Mock raise 1 lần rồi ok |
| 2 | Bọc call bằng pybreaker | fail liên tiếp → open | Lần sau fail-fast không gọi sâu |
| 3 | Hàm `run_with_ladder(question)` | — → answer + mức đã dùng | Ép fail mức 1 → xuống mức 2+ |
| 4 | Gắn Langfuse quanh `/query` | request → trace trên UI/local | Thấy span latency (và usage nếu có) |
| 5 | Chứng minh hết bậc → FAQ/message, không traceback trần | — | Client nhận JSON có kiểm soát |

---

## Deliverable

| | |
|---|---|
| **Code** | Retry + breaker + ladder + Langfuse trên đường query. |
| **Ô vàng** | Dependency giả chết → vẫn đáp ứng mức thấp hơn; có trace. |
| **Không** | Infinite retry; bỏ auth C7; session D mới. |

---

## PROVE (gợi ý)

1. Mock lỗi tạm → tenacity phục hồi.
2. Mock lỗi kéo dài → breaker mở và/hoặc ladder xuống (log mức).
3. Một request để lại trace Langfuse có latency (và cost nếu SDK trả).

## Tự kiểm

1. Retry khác breaker chỗ nào?
2. Ladder mức thấp nhất phải đảm bảo điều gì với UI?
3. Vì sao tracing không thay được eval B3?
