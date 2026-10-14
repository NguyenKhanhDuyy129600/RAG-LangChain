# D2 — Adaptive Routing · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Nền: graph [`../D1/`](../D1/).
> Code dự kiến: thêm route node hoặc conditional edge skip Searcher.
> **Chưa BUILD** cho tới khi nắm “D2 ≠ C6”.

## Mental model (kỹ thuật)

**Invariant:** Sau (hoặc thay) Planner → **quyết `need_retrieval`** → nếu True đi Searcher; nếu False **bypass** sang Writer. Không gọi HIS; không Text-to-SQL.

```
state.question
  → route_need_retrieval(state) → "search" | "write"
  → search: Searcher → Writer
  → write: Writer (docs giữ [] hoặc docs cũ có chủ đích)
```

**Fixture / heuristic demo = mô phỏng, không phải luật ngành.**

## Capability status (D2)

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
| Chào / cảm ơn / small-talk | Bypass Searcher | Vẫn embed-query mọi lần |
| Hỏi SOP / giá / quy trình trong kho | Đi Searcher | Bypass rồi đoán |
| Hỏi “đặt lịch 15h” | Không biến D2 thành booking | Tool ở **D3**; có thể vẫn bypass SOP |
| Cần chọn vector vs SQL | Để **C6** | Nhét Text-to-SQL vào D2 |

Lib: LangGraph `add_conditional_edges` (hoặc tương đương). Classifier: rule rõ trên fixture **hoặc** 1 LLM call nhỏ — không framework mới.

---

## API (lib + glue)

```python
def route_need_retrieval(state: dict) -> str:
    # user viết: return "search" hoặc "write"
    ...

# graph.add_conditional_edges(
#     "router",  # hoặc "planner"
#     route_need_retrieval,
#     {"search": "searcher", "write": "writer"},
# )
```

- **Vào:** state có câu hỏi. **Ra:** tên node tiếp theo.
- User viết điều kiện route; AI không dump full policy trừ khi stuck.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Graph |
|---|---|---|---|---|
| 1 | Hàm `need_retrieval(question) → bool` | str → bool | “xin chào” False; câu SOP True | Chưa |
| 2 | Map bool → tên nhánh | bool → `"search"`/`"write"` | Hai nhánh khác nhau | Chưa |
| 3 | `add_conditional_edges` trên graph D1 | app | Chào không gọi retriever (mock/spy); SOP có docs | Có |
| 4 | (Optional) ghi `routed: bypass|retrieve` vào state | state | In được lý do nhánh cho debug | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | Conditional skip Searcher trên graph D1. |
| **Ô vàng** | Câu không cần kho → không retrieve; câu cần kho → vẫn retrieve. |
| **Không** | C6 SQL router; D3 tools; train model riêng. |

---

## PROVE (gợi ý)

1. Câu bypass: chứng minh Searcher/retriever **không** chạy (log, mock call count).
2. Câu cần SOP: vẫn có docs / đi Searcher.
3. Giải thích một câu: D2 khác C6 chỗ nào.

## Tự kiểm

1. Bypass tiết kiệm gì? Rủi ro gì nếu bypass sai?
2. Câu đặt lịch: D2 làm gì / không làm gì?
3. Vì sao không gộp D2 vào C6?
