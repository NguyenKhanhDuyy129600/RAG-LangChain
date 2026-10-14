# A11 — RE-EVAL GATE · IMPLEMENTATION

> Sau [`OVERVIEW.md`](OVERVIEW.md). Tái dụng `src/eval` / Ragas S16 — không invent metric.

## Mental model

**Invariant:** Cùng golden + cùng cách đo → chỉ **corpus/index** đổi. So số với baseline đã ghi.

```
baseline (S16) ──┐
                 ├──► bảng delta (faithfulness, context_precision, …)
re-ingest run ───┘
```

## Capability status (A11)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa |
| **Implemented** | Harness V1 có; re-run trên corpus A chưa |
| **Tested** | Chưa (gate Phase A) |
| **Production-ready** | Chưa |

## Quyết định

| | Làm | Không |
|---|---|---|
| Metric tụt | Ghi nhận; sửa ingest/chunk (B) hoặc chấp nhận có lý do | “Cảm thấy ổn nên pass” |
| Muốn metric mới | Không trong A11 | Đổi định nghĩa giữa baseline và run mới |

## API

Tái dụng entrypoint eval hiện có (S16). User: script/notebook so bảng; chốt pass/fail theo ngưỡng đã chọn trước khi chạy.

## Thứ tự

| Bước | Việc |
|---|---|
| 1 | Xác định baseline số (file/log S16) |
| 2 | Re-ingest corpus Phase A (scope đã chốt) |
| 3 | Chạy Ragas 4 metrics |
| 4 | Bảng trước/sau + quyết định mở B1 |

## PROVE

1. Có bảng số (không chỉ “chạy được”).
2. Giải thích được metric nào liên quan ingest vs chunk.
3. Không đụng SemanticChunker A/B trong A11.

## Tự kiểm

1. A11 khác B3 chỗ nào?
2. Vì sao không được đổi công thức metric khi so baseline?
3. Pass A11 = production-ready bot?
