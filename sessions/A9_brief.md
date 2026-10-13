# A9 — Quality Gate + Metadata

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: `roadmap_docs/SYSTEM_MAP.md` — ô Quality + metadata (A9), sau PII (A8), trước chunk.
> Sau A9: checkpoint [`AUTO_FILL_V0_brief.md`](AUTO_FILL_V0_brief.md) — không nhảy sớm; không nhét `qty×giá` vào A9.

| File | Việc |
|---|---|
| [`A9_OVERVIEW.md`](A9_OVERVIEW.md) | Ba tín hiệu (OCR / quality / correctness); provenance metadata; production vs demo |
| [`A9_IMPLEMENTATION.md`](A9_IMPLEMENTATION.md) | Gate rỗng/min-length/garbled; schema 7 field; nối dispatcher |

Fixture: dùng text/PDF sẵn có (SOP sạch, chuỗi rỗng/rác) — xem IMPLEMENTATION. Không cần PII phiếu (đã A8).
