# D3 — Tool Calling + Booking

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: agent **tool** gọi HIS/CRM ([`../C5/`](../C5/)) trên graph ([`../D1/`](../D1/)).
> **Khóa:** sau **C8**; API/schema bệnh nhân–lịch từ **C5**. HITL duyệt rủi ro = [`../D5/`](../D5/) (chưa bắt buộc trong D3 demo nếu tool mock an toàn — nhưng phải nắm chỗ D5 sẽ chặn).

| File | Việc |
|---|---|
| [`OVERVIEW.md`](OVERVIEW.md) | bind_tools + ToolNode; success = API response; role + idempotency |
| [`IMPLEMENTATION.md`](IMPLEMENTATION.md) | Tool book_appointment; safety tối thiểu; PROVE |

Không framework agent mới. Không CrewAI.
