# B3 — Eval Harness = CI Gate · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Tái dùng `src/golden_dataset/run_eval.py` / Ragas S16 — **không** invent metric mới.
> Ngưỡng lấy từ bảng A11/B2 đã khóa. **1 lệnh** phải chạy non-interactive.
> Prev: [`../B2/brief.md`](../B2/brief.md) · Next: [`../C1/brief.md`](../C1/brief.md)

## Mental model (kỹ thuật)

**Invariant:** Đổi ingest/chunk (và theo policy: retrieve config) → chạy harness → nếu metric < ngưỡng đã khóa → **process fail** (pytest `assert` hoặc `sys.exit(1)`). B3 không dạy Ragas; B3 **gắn phanh**.

```
1 lệnh (vd pytest hoặc python -m ...)
  → chạy eval trên golden (full hoặc subset CI)
  → đọc scores (faithfulness, context_precision, …)
  → so threshold.json / hằng số baseline
  → pass hoặc fail
```

## Capability status (B3)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa — xác nhận khi phân biệt A11 (gate vào B) vs B3 (CI lặp) |
| **Implemented** | Script eval có; cửa CI/threshold chưa |
| **Tested** | Chưa |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| Sửa cleaner/chunk | Phải chạy được 1 lệnh eval trước khi coi xong | Chỉ test unit không đo retrieval |
| Metric tụt dưới ngưỡng | Fail rõ (exit ≠ 0 / pytest fail) | Hạ ngưỡng im lặng cho xanh |
| Eval full quá chậm cho demo | Subset cố định + ghi rõ; vẫn fail-on-drop trên subset | Bỏ hẳn assert |
| Muốn metric mới | Ngoài scope — giữ bộ A11/S16 | Viết scorer mới trong B3 |

Lib: `pytest` và/hoặc script Python gọi pipeline eval sẵn có. User viết: đọc threshold, so sánh, fail.

---

## API (lib + glue nhỏ)

```python
# Ý assert — explicit, không one-liner ẩn
scores = run_ragas_eval(...)  # tái dùng hàm/script đã có — không copy full solution
thresholds = {"faithfulness": 0.0, "context_precision": 0.0}  # thay bằng số thật từ A11/B2

for name, minimum in thresholds.items():
    value = scores[name]
    if value < minimum:
        raise AssertionError(
            name + "=" + str(value) + " < threshold " + str(minimum)
        )
```

- **Vào:** pipeline hiện tại + file ngưỡng. **Ra:** exit 0 hoặc fail.
- User nối: entrypoint duy nhất (documented trong README ngắn của harness hoặc docstring lệnh).

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | CI |
|---|---|---|---|---|
| 1 | Chốt file/ngưỡng từ số A11/B2 (có dấu) | bảng → `thresholds` | Số khớp baseline đã khóa | — |
| 2 | Bọc gọi eval thành hàm/script không hỏi prompt | — → dict scores | Chạy 1 lần ra số | Non-interactive |
| 3 | Assert từng metric ≥ ngưỡng | scores + thresholds → pass/fail | Cố ý hạ giả một ngưỡng cao → phải fail | Có |
| 4 | Document **1 lệnh** (vd `pytest tests/test_eval_gate.py -q` hoặc `python -m ...`) | — | Người khác chỉ cần lệnh đó | README 3–5 dòng trong comment/brief deliverable |
| 5 | (Optional nhẹ) Ghi chú path nào “đáng chạy lại harness” (ingest/chunk) | — | Không bắt buộc hook git | Policy |

---

## Deliverable

| | |
|---|---|
| **Code** | Harness + thresholds + **một** lệnh fail-on-drop. |
| **Ô vàng** | Cố ý làm tụt (hoặc ngưỡng giả cao) → lệnh fail; chỉnh lại → pass. |
| **Không** | Metric Ragas mới; dashboard; Phase C API; hạ ngưỡng để xanh giả. |

---

## PROVE (gợi ý)

1. Chạy 1 lệnh → pass trên baseline hiện tại.
2. Mô phỏng regression (ngưỡng cao hơn số thật hoặc mock score thấp) → lệnh fail.
3. Nói được: A11 mở cửa vào B; B3 giữ cửa trước C.

## Tự kiểm

1. B3 khác A11 ở hành vi lặp lại / CI chỗ nào?
2. Vì sao “1 lệnh” là deliverable, không chỉ “có file eval”?
3. Khi nào được hạ ngưỡng — và vì sao không được làm im lặng?
