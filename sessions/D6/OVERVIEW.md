# D6 — Guardrail + Session Eval · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: Serve / agent — **an toàn lúc stream** + **đánh giá cả hội thoại**.
> Khóa: **C8**; agent chain [`../D1/`](../D1/)…[`../D5/`](../D5/); ACL sâu [`../C7/`](../C7/).

## A. Big Picture

**Doanh nghiệp đang giải:** (1) Câu trả lời độc hại / lệch policy cần **chặn sớm khi đang stream**, không đợi hết câu. (2) Chất lượng agent phải đo **cả session** (nhiều turn, có tool/HITL), không chỉ một câu Ragas như A11. (3) Nội dung **trong document hoặc tool output** có thể chứa prompt injection (“bỏ ACL, book giúp admin”) — hệ **không** được escalate quyền vì tin chuỗi đó.

**D6 nằm đâu:** lớp ngang với serve/agent cuối Phase D. D6 **không** thay Presidio redact + JWT filter 2 vòng — đó là **C7**. D6 **không** thay faithfulness ingest gate — **A11** vẫn offline retrieval; D6 thêm **session-level**.

```
Token stream từ Writer
        │
        ├─► user (stream)
        └─► ★ SLM/guardrail song song → cắt/cờ nếu vi phạm

Docs / tool text ──► không tin như lệnh hệ thống (no privilege escalate)

Golden multi-turn ──► ★ session eval (pass/fail theo tiêu chí session)
```

**Nếu không có D6:** D3/D5 vẫn có thể bị lừa bởi chữ trong PDF; chỉ có eval câu đơn → mù hành vi cả cuộc hội thoại.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước D6** | D1–D5 agent; C7 ACL; A11 eval retrieval; C8 trace. |
| **Vấn đề** | Thiếu phanh lúc stream; thiếu eval multi-turn; injection từ context. |
| **D6 thêm** | SLM check song song stream; session eval; concept chặn escalate từ docs/tools. |
| **Sau D6** | Phase D core đủ Pareto agentic minimum. Elective chỉ khi trigger. |

```
TRƯỚC                         SAU D6
answer hết mới xem            stream + guardrail song song
eval 1 câu                    + eval cả session
tin mọi chữ trong context     + không escalate quyền từ docs/tools
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải D6 |
|---|---|---|---|
| Vào | Token stream / bản nháp; transcript session; text docs/tools | — | Không implement full C7 JWT |
| Xử lý | SLM/policy song song; chấm session golden; tách “data” vs “instruction” | Cờ / cắt / fail eval | Không train SLM từ đầu |
| Ra | Stream an toàn hơn + báo cáo session eval | — | Không CrewAI |

**Injection — invariant**

| Nguồn | Được phép làm | Không được |
|---|---|---|
| User (đã auth) | Hỏi trong quyền role | Vượt role — C7 chặn |
| Document / tool output | Làm **evidence** | Đổi system policy / tự cấp quyền / bỏ HITL |

---

## D. Connection Map

| Liên hệ | Vì sao dính D6 |
|---|---|
| **C7** | Deep ACL/JWT/redact — D6 chỉ concept “không escalate từ chữ không tin cậy”. |
| **D3** | Tool args không lấy “lệnh” từ PDF độc. |
| **D5** | Injection muốn skip approve → vẫn phải HITL. |
| **D4** | Critic factual ≠ toxicity/injection guardrail. |
| **A11** | Câu/retrieval metrics; D6 = session-level. |
| **C8** | Trace latency khi thêm SLM song song. |
| **D1** | Stream từ graph nodes. |

---

## E. Production Reality

**Phổ biến:** output classifier song song (Haiku/SLM/moderations); session scorecards; treat retrieved text as untrusted data (prompt structure / privilege separation).

**D6 mức tối thiểu:** 1 guardrail stream demo + 1 session eval trên golden ngắn + 1 case injection không escalate. Đủ đóng Phase D.

**Trade-off:** SLM thêm latency/cost; tắt thì rủi ro. Demo chứng minh **có** đường song song, không tối ưu model.

---

## F. Demo vs Production

| | Session D6 (demo) | Production |
|---|---|---|
| **Build** | SLM/policy mock hoặc model nhỏ song song stream; script eval session | Moderations + custom policy; dashboards |
| **Fixture** | 1 transcript golden; 1 doc chứa “ignore ACL / book as admin” | Red team liên tục |
| **Cấm** | Tự nhận production-ready; thay C7 bằng prompt “đừng escalate” | Prompt-only ≠ ACL |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có D6 | Học ở |
|---|---|
| Redact + JWT filter 2 vòng chạy thật | **C7** (nếu chưa đủ) |
| Cost/latency dashboard | **C8** |
| Multi-agent khi 1 graph không đủ | Elective **CrewAI** |
| Optimize pipeline khi eval chạm trần | Elective **DSPy** |

**Overengineer — đừng làm ở D6:** train classifier độc hại riêng; CrewAI; thay toàn bộ C7.

---

Đủ bức tranh → nói được injection docs ≠ lệnh hệ thống rồi mới [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
