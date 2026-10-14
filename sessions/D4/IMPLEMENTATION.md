# D4 — Critic / Self-check · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Nền: [`../D1/`](../D1/); thước [`../A11/`](../A11/).
> Code dự kiến: node Critic + đếm vòng trên state; nhánh abstain.
> **Chưa BUILD** cho tới khi nắm max 2 + abstain.

## Mental model (kỹ thuật)

**Invariant:** Có `draft` + `docs` → Critic hỏi **Is_Supported** → nếu không và `repair_count < 2` thì quay sửa/retrieve nhẹ và tăng đếm → nếu vẫn không → **abstain** (không đoán). Không loop vô hạn.

```
state: draft, docs, repair_count
  → critic: supported?
        yes → END (trả draft)
        no + repair_count < 2 → repair_count += 1 → (writer hoặc searcher) → critic
        no + repair_count >= 2 → answer = abstain_message
```

## Capability status (D4)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa |
| **Implemented** | Chưa |
| **Tested** | Chưa |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| Draft bám docs | Pass ra user | Vẫn loop “cho chắc” vô ích |
| Draft mâu thuẫn / bịa | Không pass; repair ≤ 2 | Im lặng trả bịa |
| Docs rỗng / không liên quan | Abstain sớm hoặc sau loop | Bịa từ parametric memory |
| Booking API | Không dùng Critic thay response API | — |
| Muốn optimize prompt | Để elective DSPy khi trigger | DSPy trong D4 |

Lib: cùng LLM stack; LangGraph conditional edges. Critic có thể LLM JSON `{supported: bool, reason}` — user viết parse explicit.

---

## API (lib + glue)

```python
def critic(state: dict) -> dict:
    # vào: draft, docs
    # ra: {"supported": bool, "critique": str}  # hoặc gộp vào state
    ...

def route_after_critic(state: dict) -> str:
    if state.get("supported"):
        return "end"
    if state.get("repair_count", 0) >= 2:
        return "abstain"
    return "repair"
```

- **Vào:** draft + evidence. **Ra:** nhánh end / repair / abstain.
- Abstain message: nói rõ **không đủ bằng chứng** — không bịa SOP.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh | Graph |
|---|---|---|---|---|
| 1 | `is_supported(draft, docs) → bool` | text+docs → bool | Bịa → False; trích đúng → True | Unit |
| 2 | State `repair_count` | int | Tăng mỗi vòng repair | — |
| 3 | Conditional edges max 2 | graph | Lần 3 không repair nữa → abstain | Có |
| 4 | Docs rỗng → abstain | — | Không answer chắc | Có |

---

## Deliverable

| | |
|---|---|
| **Code** | Critic + trần 2 vòng + abstain trên graph. |
| **Ô vàng** | Câu bịa không lọt; evidence yếu → abstain. |
| **Không** | DSPy; CrewAI debate; thay A11 offline eval. |

---

## PROVE (gợi ý)

1. Draft supported → 0 repair, trả answer.
2. Draft không supported → có repair và/hoặc abstain; không quá 2 repair.
3. Nói được liên hệ: D4 runtime vs A11 faithfulness offline.

## Tự kiểm

1. Vì sao cần trần số vòng?
2. Abstain khác “model lỗi” thế nào?
3. D4 có chứng minh booking API success không? Vì sao?
