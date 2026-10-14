# C6 — Router + Text-to-SQL · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Nền DB: [`../C5/brief.md`](../C5/brief.md).
> Lib: LangChain `SQLDatabase` + `create_sql_query_chain`. Retry execute ≤2. Không GraphRAG.

## Mental model (kỹ thuật)

**Invariant:** Câu hỏi → **router** chọn `vector` hoặc `sql`. Nhánh SQL: **schema injection** → sinh query → **execute** → nếu lỗi SQL thì sửa/retry **tối đa 2**; hết lượt thì trả lỗi rõ, không bịa rows.

```
question
  → route ∈ {vector, sql}
  → sql: db.get_table_info() → chain → SQL
  → execute
       fail → (retry_count < 2) → lại với error message
       ok   → format answer từ rows
```

## Capability status (C6)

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
| Hỏi SOP / chính sách | Route **vector** | SQL vào bảng không liên quan |
| Hỏi lịch / thẻ / BN theo mã | Route **sql** | Embed rồi đoán số liệu |
| SQL sai cột/cú pháp | Retry ≤2 kèm error | Blind retry vô hạn |
| Cần đặt lịch (ghi) | Để **D3** | `INSERT` lung tung trong C6 demo đọc |

Lib: `langchain_community.utilities.SQLDatabase`, `create_sql_query_chain` (đúng package version project).

---

## API (lib-call chuẩn)

```python
from langchain_community.utilities import SQLDatabase
from langchain.chains import create_sql_query_chain  # hoặc import path theo version đang pin

db = SQLDatabase.from_uri(os.environ["DATABASE_URL"])
# table_info = db.get_table_info()  # schema injection nguồn

# chain = create_sql_query_chain(llm, db)
# sql = chain.invoke({"question": question})
# rows = db.run(sql)  # hoặc execute an toàn hơn — user chọn API run phù hợp
```

Router: user viết hàm/decision — embedding similarity tới prototype câu, hoặc LLM classify 2 nhãn — **không** dump full solution.

- **Vào:** question. **Ra:** nhánh + answer từ rows hoặc từ RAG.
- Giới hạn: chỉ `SELECT` (policy demo).

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | `SQLDatabase.from_uri` + `get_table_info` | URL → schema text | Thấy tên bảng C5 |
| 2 | `create_sql_query_chain` → sinh SQL 1 câu seed | question → SQL string | SQL có SELECT + tên bảng đúng |
| 3 | Execute + format | SQL → rows/answer | Khớp seed đã biết |
| 4 | Validation loop: bắt lỗi → retry ≤2 | bad SQL → fixed hoặc fail | Cố ý cột sai → sau ≤2 không crash process |
| 5 | Router gắn `/query`: 1 câu SOP → vector; 1 câu lịch → sql | — | Hai nhánh đúng |

---

## Deliverable

| | |
|---|---|
| **Code** | Router 2 nhánh + SQL chain + retry≤2. |
| **Ô vàng** | Câu lịch/thẻ đi SQL đúng seed; câu SOP không đi SQL. |
| **Không** | GraphRAG; book lịch D3; qty×price; DDL. |

---

## PROVE (gợi ý)

1. Câu structured (lịch/thẻ) → sql → đúng row seed.
2. Câu SOP → vector (không sinh SQL chính).
3. SQL lỗi cố ý → retry rồi dừng ≤2; không trả số bịa khi execute fail.

## Tự kiểm

1. Tín hiệu nào để chọn sql vs vector?
2. Schema injection giải quyết lỗi gì?
3. C6 khác D3 chỗ nào (đọc vs side-effect)?
