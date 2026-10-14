# C5 — Postgres HIS/CRM + seed

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: **Structured store** — bệnh nhân / lịch / thẻ (không phải vector).
> Trước: [`../C4/brief.md`](../C4/brief.md). Sau: [`../C6/brief.md`](../C6/brief.md) (Text-to-SQL trên schema này).
> Cross sau: tool booking [`../D3/brief.md`](../D3/brief.md) gọi API/HIS dựa nền C5.

| File | Việc |
|---|---|
| [`OVERVIEW.md`](OVERVIEW.md) | Vì sao cần Postgres cạnh Chroma; entity clinic |
| [`IMPLEMENTATION.md`](IMPLEMENTATION.md) | SQLAlchemy models + seed; PROVE |

Postgres service: ideally đã có trong [`../C2/brief.md`](../C2/brief.md). C5 = schema + data giả.
