# C5 — Postgres HIS/CRM + seed · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: **HIS/CRM structured**. Trước: [`../C4/brief.md`](../C4/brief.md). Sau: [`../C6/brief.md`](../C6/brief.md).
> Chuỗi: **C5 → C6 → D3** ([`../D3/brief.md`](../D3/brief.md)).

## A. Big Picture

**Doanh nghiệp đang giải:** “Lịch hẹn của bệnh nhân X tuần này?” là **dòng trong DB**, không phải đoạn SOP trong Chroma. Cần Postgres (HIS/CRM giả lập) cạnh kho vector.

**C5 nằm đâu:** sau hạ tầng postgres (C2) và serve cơ bản. **Trước** router + text-to-SQL (C6). Agent đặt lịch (D3) dựa bảng này.

```
Chroma = SOP / kiến thức văn bản
Postgres = ★ C5 bệnh nhân, lịch hẹn, thẻ thành viên
        │
        └── C6 sẽ SQL; D3 sẽ tool ghi/đọc
```

**Nếu không có C5:** C6 không có schema thật để inject; D3 không có chỗ book.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C5** | Compose có thể đã có container postgres trống. Bot chỉ vector. |
| **Vấn đề** | Câu hỏi số liệu / lịch / hạng thẻ không có nguồn structured. |
| **C5 thêm** | SQLAlchemy models + seed synthetic (không PII thật). |
| **Sau C5** | Có DB query được bằng SQL tay. Router/SQL chain = C6. |

```
TRƯỚC                    SAU C5
postgres trống           tables + rows seed clinic
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C5 |
|---|---|---|---|
| Vào | Connection URL | — | Không text-to-SQL LLM |
| Xử lý | Định nghĩa bảng + quan hệ; seed | — | Không JWT row-level đầy đủ (C7) |
| Ra | DB có patients / appointments / membership cards (đúng tên schema mày chọn, đủ 3 nhóm) | — | Không qty×price hóa đơn RAG |

**Ba nhóm entity tối thiểu (roadmap):** bệnh nhân · lịch hẹn · thẻ (điểm/hạng).

---

## D. Connection Map

| Liên hệ | Vì sao dính C5 |
|---|---|
| **C2** | Service postgres trong compose. |
| **C6** | Schema injection + SQL chain đọc DB này. |
| **D3** | Tool booking / đọc lịch trên cùng nguồn. |
| **C7** | Auth ai được xem hàng — sau; seed dùng dữ liệu giả. |
| **A5** | Bảng giá lookup khác HIS — đừng gộp. |

---

## E. Production Reality

**Phổ biến:** schema version (Alembic), RLS, PII columns mã hóa, read replica.

**C5 mức tối thiểu:** models + seed chạy được. Đủ nền C6/D3.

**Trade-off:** schema đơn giản học nhanh ≠ HIS thật. Ghi rõ demo.

---

## F. Demo vs Production

| | Session C5 (demo) | Production |
|---|---|---|
| **Build** | SQLAlchemy + seed giả | Migration, backup, RLS, audit |
| **Data** | Tên/SĐT synthetic | PII thật → cần C7/compliance |
| **Cấm** | Coi seed = đã có Text-to-SQL / agent book | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C5 | Học ở |
|---|---|
| LLM → SQL an toàn | **C6** |
| Agent gọi tool book | **D3** |
| ACL trên API | **C7** |

**Overengineer — đừng làm ở C5:** full HIS; GraphQL; nhúng vector vào mọi cột.

---

Đủ bức tranh → [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
