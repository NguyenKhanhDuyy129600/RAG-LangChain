# D5 — Human-in-the-loop ⭐

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: **interrupt → approve → resume** trước side-effect rủi ro (booking D3).
> **Khóa:** sau **C8**; cần checkpoint [`../D1/`](../D1/) + tool [`../D3/`](../D3/). Không HITL mọi câu chào.

| File | Việc |
|---|---|
| [`OVERVIEW.md`](OVERVIEW.md) | Chỉ hành động rủi ro; resume từ checkpoint; xác nhận tool chạy sau resume |
| [`IMPLEMENTATION.md`](IMPLEMENTATION.md) | interrupt / approve / resume; PROVE |

MemorySaver (hoặc checkpointer) bắt buộc. Không CrewAI human layer riêng.
