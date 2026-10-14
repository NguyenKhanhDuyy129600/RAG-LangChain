# Sessions — mục lục brief

> Mỗi bài = **một folder**. Chuẩn 2 tầng (từ A7/A8 trở đi và mọi bài còn lại):
>
> | File | Việc |
> |---|---|
> | `brief.md` | Pointer + prev/next + chỗ trên map |
> | `OVERVIEW.md` | Hiểu hệ (A–G), không code BUILD |
> | `IMPLEMENTATION.md` | API / bước BUILD / PROVE / tự kiểm |
>
> A0, A3–A6: brief một khối (pass trước khi chuẩn 2 tầng) — giữ nguyên trong folder.
> Tiến độ ngày/điểm: chỉ `roadmap_docs/ROADMAP_V2.md`. Map capability: `roadmap_docs/SYSTEM_MAP.md`.

## Chuỗi khóa (core)

```
A0 → A1 → A2 → A3 → A4 → A5 → A6 → A7 → A8 → A9
                                              ↓
                                    AUTO_FILL_V0 (checkpoint build, không credit session)
                                              ↓
                                         A10 → A11 ──GATE──► B1 → B2 → B3
                                                                  ↓
                                                         C1 → … → C8
                                                                  ↓
                                                         D1 → … → D6
```

**Khóa cứng:** B sau A11 · C sau B3 · D sau C8.  
**Không hai session ⭐ liền nhau** (A10, C7, C8, D1, D5… — xem lịch `ROADMAP_V2`).

## Phase A — Ingest

| ID | Folder | Trạng thái brief | Ghi chú |
|---|---|---|---|
| A0 | [`A0/`](A0/brief.md) | legacy 1 file | Cascade skeleton ✓ |
| A1–A2 | — | không file riêng | Pass sớm; spec trong roadmap |
| A3–A6 | [`A3/`](A3/brief.md) … | legacy 1 file | ✓ |
| A7 | [`A7/`](A7/brief.md) | 2 tầng | ✓ OCR |
| A8 | [`A8/`](A8/brief.md) | 2 tầng | ✓ PII |
| A9 | [`A9/`](A9/brief.md) | 2 tầng | đang học |
| AUTO_FILL_V0 | [`AUTO_FILL_V0/`](AUTO_FILL_V0/brief.md) | 2 tầng | checkpoint sau A9 |
| A10 | [`A10/`](A10/brief.md) | 2 tầng | Long docs ⭐ |
| A11 | [`A11/`](A11/brief.md) | 2 tầng | RE-EVAL GATE |

## Phase B — Chunk & eval harness

| ID | Folder |
|---|---|
| B1 | [`B1/`](B1/brief.md) |
| B2 | [`B2/`](B2/brief.md) |
| B3 | [`B3/`](B3/brief.md) |

## Phase C — Serve & secure

| ID | Folder |
|---|---|
| C1–C8 | [`C1/`](C1/brief.md) … [`C8/`](C8/brief.md) |

Nổi bật: **C7** = redact + JWT (khác A8 chỉ block).

## Phase D — Agentic minimum

| ID | Folder |
|---|---|
| D1–D6 | [`D1/`](D1/brief.md) … [`D6/`](D6/brief.md) |

## Electives

Không có folder sẵn. Chỉ mở khi trigger trong `ROADMAP_V2.md` (query transforms sau B2, RAPTOR, …).
