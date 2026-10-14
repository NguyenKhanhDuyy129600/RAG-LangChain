# C6 — Router + Text-to-SQL · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: **Router + SQL retriever**. Trước: [`../C5/brief.md`](../C5/brief.md). Sau: [`../C7/brief.md`](../C7/brief.md).
> Chuỗi: **C5 → C6 → D3**.

## A. Big Picture

**Doanh nghiệp đang giải:** cùng một chatbot — “Quy trình hủy lịch thế nào?” → **vector/SOP**; “Lịch hẹn mã BN001 ngày mai?” → **SQL**. Sai đường = ảo giác hoặc bỏ sót số liệu.

**C6 nằm đâu:** sau schema seed C5 + API query. **Trước** PII redact/ACL sâu (C7). D3 dùng tool trên DB; C6 dạy **route + text-to-SQL** đọc.

```
Câu hỏi
   → ★ Router: vector | sql
        │
        ├── vector → Chroma / RAG cũ
        └── sql → schema inject → LLM SQL → execute → (lỗi? retry ≤2)
```

**Nếu không có C6:** mọi câu đổ embedding → lịch/thẻ sai; hoặc SQL mù không validate.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C6** | C5: bảng + seed. `/query` chủ yếu semantic. A5: fact giá (lookup) — khác SQL HIS. |
| **Vấn đề** | Không phân loại đường đi; SQL sinh ra có thể sai syntax/cột. |
| **C6 thêm** | Router semantic (vector vs sql) + `SQLDatabase` + `create_sql_query_chain` + vòng validate/retry ≤2. |
| **Sau C6** | Hỏi lịch/thẻ đi SQL; hỏi SOP đi vector. Agent book = D3 (ghi/side-effect). |

```
TRƯỚC                         SAU C6
mọi câu → vector              route → vector | sql(+retry)
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C6 |
|---|---|---|---|
| Vào | Câu hỏi + schema C5 | Route | Không GraphRAG |
| Xử lý SQL | Schema injection vào prompt | Sinh SQL → execute | Không DDL/DROP |
| Lỗi SQL | Message lỗi | Retry ≤2 rồi fail rõ | Infinite loop |
| Ra | Rows → câu trả lời có căn cứ | — | Không coi LLM nói đúng khi execute fail |

**Router tín hiệu:** dựa **loại câu trả lời cần** (dòng DB vs đoạn SOP), không chỉ keyword cứng — gần tinh thần A5 (authority/schema có field thì structured).

---

## D. Connection Map

| Liên hệ | Vì sao dính C6 |
|---|---|
| **C5** | Schema + seed là nguồn inject và execute. |
| **A5** | Lookup giá ≠ text-to-SQL HIS; cùng ý “đừng embed số liệu có nguồn structured”. |
| **D3** | Tool calling / book — side-effect; C6 tập trung đọc SQL + route. |
| **C1** | Router nằm trong `/query`. |
| **C7** | Ai được xem hàng SQL — ACL; C6 demo quyền tối thiểu hoặc role cố định. |

---

## E. Production Reality

**Phổ biến:** allowlist bảng/cột; read-only user; validation; human review câu nhạy; timeout.

**C6 mức tối thiểu:** route 2 nhánh + SQL chain + retry ≤2. Đủ Pareto.

**Trade-off:** LLM router chậm hơn embedding classifier; embedding classifier kém edge case. Demo chọn một cách **có chủ đích**, ghi rõ.

---

## F. Demo vs Production

| | Session C6 (demo) | Production |
|---|---|---|
| **Build** | 2-way router + SQL chain + retry≤2 | Allowlist, sandbox, audit, multi-dialect |
| **Schema** | Inject toàn bộ schema nhỏ C5 | Chỉ view an toàn |
| **Cấm** | Cho LLM `DROP`/`UPDATE`; GraphRAG trong C6 | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C6 | Học ở |
|---|---|
| Ghi lịch / tool side-effect | **D3** |
| ACL + PII trên kết quả | **C7** |
| Resilience khi LLM/SQL down | **C8** |

**Overengineer — đừng làm ở C6:** GraphRAG; RAPTOR; self-correct 10 vòng.

---

Đủ bức tranh → giải thích khi nào sql vs vector rồi [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
