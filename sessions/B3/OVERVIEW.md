# B3 — Eval Harness = CI Gate · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: ô **[9] Eval** trên `roadmap_docs/SYSTEM_MAP.md` (A11 đo lần đầu / B3 đóng CI).
> Prev: [`../B2/brief.md`](../B2/brief.md) · Ref: [`../A11/brief.md`](../A11/brief.md) · Next Phase C: [`../C1/brief.md`](../C1/brief.md)

## A. Big Picture

**Doanh nghiệp đang giải:** ai đó sửa cleaner, chunk, hoặc knobs retrieve → merge → bot tụt điểm **không ai biết** cho tới khi khách phàn nàn. Cần **cửa tự động**: một lệnh (CI/local) chạy eval; **fail** nếu metric dưới ngưỡng đã khóa.

**B3 nằm đâu:** sau **B1** (chunk có số) + **B2** (retrieve không regression). A11 = gate **vào** Phase B bằng bảng số thủ công/bán tự động; B3 = **đóng** eval thành harness tái sử dụng trước Phase C.

```
Đổi ingest / chunk / (tuỳ policy) retrieve config
        │
        ▼
   ★ B3: 1 lệnh → chạy golden + Ragas (hoặc subset CI)
        │
        ├── metric ≥ ngưỡng (baseline A11/B2 đã khóa) → PASS
        └── tụt → FAIL (chặn merge / báo đỏ)
```

**Nếu không có B3:** A11/B1/B2 chỉ là bài học một lần — lần sửa sau không có phanh.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước B3** | Có script/eval S16 + số A11/B1/B2 nhưng chạy tay, dễ quên. |
| **Vấn đề** | Đổi code không gắn “phải giữ metric”. |
| **B3 thêm** | Harness: **1 lệnh** + ngưỡng + exit code fail khi tụt. |
| **Sau B3** | Phase C (API/Docker…) xây trên nền có phanh eval. Chưa online eval production đầy đủ. |

```
TRƯỚC                      SAU B3
eval chạy khi nhớ          eval gắn lệnh/CI; tụt = fail
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải B3 |
|---|---|---|---|
| Vào | Code/pipeline hiện tại + golden + baseline ngưỡng (từ A11/B2) | — | Không thiết kế metric mới |
| Xử lý | Script/pytest gọi collect + Ragas (tái dùng) | So sánh với threshold | Không RAPTOR; không rewrite |
| Ra | PASS/FAIL + log số | Exit code ≠ 0 nếu tụt | Không thay FastAPI (C1) |

**Hai lớp eval — đừng gộp**

| Lớp | Session | Nghĩa |
|---|---|---|
| Re-eval sau ingest lớn | **A11** | Chứng minh L2P không phá bot — gate vào B |
| Harness lặp lại / CI | **B3** | Mọi đổi sau này vẫn bị đo — cửa trước C |

---

## D. Connection Map

| Liên hệ | Vì sao dính B3 |
|---|---|
| **A11** | Cho baseline + chứng minh lần đầu; B3 **đóng băng ngưỡng** để tái dùng. |
| **B1** | Đổi chunk sau này phải qua harness — không chọn lại bằng cảm giác. |
| **B2** | Config retrieve đã khóa; CI phát hiện regression sau commit. |
| **S16** | Code Ragas 4 metrics — mở rộng thành cửa, không dạy lại lý thuyết. |
| **Phase C** | C1+ chỉ sau khi có phanh (roadmap: C khóa tới B3). |
| **Electives** | Vẫn theo trigger; CI có thể bắt tụt sau thí nghiệm elective. |

---

## E. Production Reality

**Phổ biến:** PR chạm `ingestion/` / `chunk` / `retriever` → job eval (full hoặc smoke subset) → block merge nếu dưới SLO.

**B3 mức tối thiểu:** một lệnh local (pytest hoặc script) fail khi dưới ngưỡng; đủ để hiểu cửa CI — chưa bắt buộc gắn GitHub Actions nếu môi trường chưa sẵn (nhưng thiết kế **sẵn** chạy non-interactive).

**Trade-off:** eval full chậm/tốn token → CI có thể chạy subset + full đêm; demo chọn subset **có chủ đích** nhưng vẫn fail-on-drop thật trên subset đó.

---

## F. Demo vs Production

| | Session B3 (demo) | Production |
|---|---|---|
| **Build** | 1 lệnh + threshold file/env + assert | CI cloud, flake policy, cost budget |
| **Ngưỡng** | Khoá từ số A11/B2 (ghi rõ) | SLO theo release + alert |
| **Cấm** | “Chạy eval khi rảnh” = đã có CI gate; đổi ngưỡng xuống để xanh giả | Fail flaky không điều tra |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có B3 | Học ở |
|---|---|
| API `/query` public | **C1** |
| Docker / store server | **C2** |
| Online eval / tracing cost | **C8** / D6 |
| Metric kẹt dù CI xanh trên offline | Elective transforms / model (trigger) |

**Overengineer — đừng làm ở B3:** dashboard eval đầy đủ; A/B online; đổi bộ metric Ragas; làm lại B1/B2 bên trong harness.

---

Đủ bức tranh → nói được A11 vs B3 khác nhau rồi [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
