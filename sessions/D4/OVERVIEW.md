# D4 — Critic / Self-check · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: Serve / agent — **kiểm câu trả lời có được docs hỗ trợ**.
> Khóa: **C8**; graph [`../D1/`](../D1/); thước đo liên quan [`../A11/`](../A11/).

## A. Big Picture

**Doanh nghiệp đang giải:** bot y tế/phòng khám **không được đoán**. Nếu retrieval yếu mà Writer vẫn tự tin → rủi ro lâm sàng / uy tín. Cần vòng **self-check**: mỗi claim quan trọng có được evidence support không? Không đủ → sửa có giới hạn vòng, hoặc **abstain** (từ chối trả lời chắc).

**D4 nằm đâu:** sau Writer (hoặc node Critic song song cuối). D4 **không** thay quality ingest ([`../A9/`](../A9/)). D4 **không** đo lại toàn corpus như A11 — A11 là **eval**; D4 là **runtime guard** trên một câu trả lời. D4 **không** duyệt side-effect — [`../D5/`](../D5/).

```
Searcher → Writer → draft
        │
        ▼
   ★ D4 Is_Supported?
        │ có → trả user
        │ không → (loop ≤ 2) rewrite/retrieve nhẹ
        │ hết vòng vẫn yếu → abstain
```

**Nếu không có D4:** D2 bypass + Writer thoải mái = hallucination; faithfulness A11 thấp mà runtime không chặn.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước D4** | D1–D3 có thể trả lời/tool; A11 đo faithfulness offline. |
| **Vấn đề** | Offline eval không chặn câu xấu lúc chạy. |
| **D4 thêm** | Critic Is_Supported, **max 2** vòng, abstention khi yếu. |
| **Sau D4** | Runtime có phanh. Chưa HITL (D5), chưa guardrail injection (D6). |

```
TRƯỚC                    SAU D4
Writer ──► user          Writer ──► Critic ──► ok / loop≤2 / abstain
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải D4 |
|---|---|---|---|
| Vào | `draft` + `docs` (evidence) | — | Không book HIS (D3) |
| Xử lý | Chấm supported / không | Loop ≤ 2 rồi dừng | Không tối ưu prompt bằng DSPy |
| Ra | Final answer **hoặc** abstain message | — | Không đổi ACL (C7) |

**Abstention ≠ lỗi hệ thống:** là hành vi đúng khi evidence yếu.

---

## D. Connection Map

| Liên hệ | Vì sao dính D4 |
|---|---|
| **A11** | Faithfulness/citation = thước offline cùng tinh thần “có support mới nói”. |
| **D1** | Critic = thêm node + edge quay lại có trần. |
| **D2** | Bypass retrieve → Critic phải bắt được draft không evidence. |
| **D3** | Thành công booking vẫn lấy từ API; Critic không “chữa” API fail thành success. |
| **D5** | Abstain text ≠ approve side-effect. |
| **D6** | Guardrail độc hại / injection — tầng khác Critic factual support. |

---

## E. Production Reality

**Phổ biến:** NLI/LLM-as-judge trên claim↔passage; max repair loops; escalate human khi abstain; dashboard faithfulness.

**D4 mức tối thiểu:** Is_Supported + max 2 + abstain. Đủ Pareto “không đoán mò”.

**Trade-off:** vòng nhiều →Latency/cost; vòng 0 → không phanh. Roadmap chốt **max 2**.

---

## F. Demo vs Production

| | Session D4 (demo) | Production |
|---|---|---|
| **Build** | Node critic + đếm vòng trên state | Judge model riêng, calibrate threshold |
| **Fixture** | 1 draft bịa trái docs; 1 draft bám docs; 1 docs rỗng → abstain | Golden + A11 regression |
| **Cấm** | Loop vô hạn; coi critic pass = production-ready | Runtime critic ≠ thay A11 eval định kỳ |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có D4 | Học ở |
|---|---|
| Duyệt ghi DB / book | **D5** |
| Injection / privilege | **D6** + **C7** |
| Đo corpus sau ingest | **A11** |
| Tối ưu prompt systematic | Elective **DSPy** (chỉ khi eval chạm trần) |

**Overengineer — đừng làm ở D4:** multi-agent debate; DSPy; train NLI riêng.

---

Đủ bức tranh → nối được abstain với A11 rồi mới [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
