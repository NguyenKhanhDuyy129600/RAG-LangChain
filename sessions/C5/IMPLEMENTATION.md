# C5 — Postgres HIS/CRM + seed · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md).
> Postgres: ưu tiên service từ C2. Tiếp nối: [`../C6/brief.md`](../C6/brief.md), sau đó [`../D3/brief.md`](../D3/brief.md).
> Dữ liệu seed = **synthetic**. Không Text-to-SQL trong C5.

## Mental model (kỹ thuật)

**Invariant:** Kiến thức văn bản nằm Chroma; **sự thật giao dịch/lịch/thẻ** nằm Postgres qua model SQLAlchemy + seed tái lập được.

```
engine/session
  → create tables (patients, appointments, cards/membership)
  → seed N rows giả
  → SELECT tay chứng minh
```

## Capability status (C5)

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
| Cần lưu BN / lịch / thẻ | Bảng quan hệ rõ FK | Nhét JSON vào một cột “data” mù |
| Chạy lại demo | Seed idempotent hoặc drop+seed có kiểm soát | Phụ thuộc dữ liệu tay trên UI |
| Hỏi bằng ngôn ngữ tự nhiên | Để **C6** | Nhúng LLM SQL trong C5 |
| Đặt lịch agent | Để **D3** | Viết agent trong C5 |

Lib: **SQLAlchemy** (+ driver postgres phù hợp async/sync repo đang dùng).

---

## API (lib-call chuẩn)

```python
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship, Session

Base = declarative_base()

# class Patient(Base): ...
# class Appointment(Base): ...
# class MembershipCard(Base): ...  # hoặc tên tương đương “thẻ”

# engine = create_engine(os.environ["DATABASE_URL"])
# Base.metadata.create_all(engine)
# with Session(engine) as session:
#     session.add_all([...])  # seed synthetic
#     session.commit()
```

- **Vào:** `DATABASE_URL`. **Ra:** bảng + rows; query SQL/ORM được.
- User viết: 3 model + quan hệ tối thiểu + script seed.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | Kết nối postgres (compose/local) | URL → engine ok | `SELECT 1` |
| 2 | Định nghĩa 3 nhóm model + FK | class → tables | `create_all` thành công |
| 3 | Seed synthetic (≥ vài BN, vài lịch, vài thẻ) | — → rows | `count(*)` > 0 mỗi bảng |
| 4 | Query tay 1 join (BN–lịch hoặc BN–thẻ) | — → rows | In ra được lịch/thẻ của 1 BN |
| 5 | Ghi note schema (tên cột) cho C6 inject | markdown ngắn optional | C6 đọc được |

---

## Deliverable

| | |
|---|---|
| **Code** | Models SQLAlchemy + seed chạy 1 lệnh. |
| **Ô vàng** | DB có dữ liệu clinic giả; join được. |
| **Không** | `create_sql_query_chain`; JWT; qty×price. |

---

## PROVE (gợi ý)

1. Seed chạy lại được (hoặc quy trình clear+seed rõ).
2. Ít nhất một query join trả đúng quan hệ BN–lịch hoặc BN–thẻ.
3. Giải thích: câu nào phải vào Postgres vs Chroma.

## Tự kiểm

1. Chroma không thay Postgres chỗ nào?
2. C5 giao gì cho C6?
3. D3 sẽ đụng bảng nào khi book lịch?
