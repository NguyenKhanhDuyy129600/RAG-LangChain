# D4 — CRITIC / SELF-CHECK · BRIEF (OPTIMIZED)

> **Mục tiêu:** Thêm runtime evidence check + repair có trần + abstain vào RAG Clinic. **STANDARD theo khối lượng kỹ thuật**, không giới hạn số giờ.  
> **Trước:** [`../D3/brief.md`](../D3/brief.md) · **Sau:** [`../D5/brief.md`](../D5/brief.md).  
> **Nền:** D1 StateGraph (chưa có Critic), D2 adaptive routing, A11/B3 eval, D3 tool-result contract.

## A. WHY LEARN / PRODUCTION REALITY

Một câu trả lời trôi chảy không có nghĩa đúng tài liệu. Bot phòng khám có thể đoán giá dịch vụ, hướng dẫn vượt SOP, hoặc trả lời khi không tìm thấy bằng chứng. Cần runtime gate kiểm **claim ↔ evidence**, không dựa mỗi offline Ragas.

**Cần phân biệt:** `faithful to supplied docs` ≠ `factually/clinically correct`; docs cũ hoặc sai thì câu trả lời có thể bám docs mà vẫn sai thực tế. Critic LLM cũng có false pass và false reject; D4 giảm rủi ro, **không đảm bảo 100%**.

## B. CONNECTION MAP

```text
D1/D2 Searcher → Writer tạo draft + citations/context IDs
                            ↓
                   D4 Critic (structured verdict)
                   ├─ supported → final answer
                   ├─ unsupported + sửa được + repair_count < 2
                   │     ├─ draft lỗi → rewrite dựa trên docs hiện có
                   │     └─ evidence thiếu → retrieve bổ sung (nếu nguồn hợp lệ)
                   └─ evidence rỗng / policy nghiêm / hết lượt → abstain

A11/B3: bộ golden và eval offline đo lại tác động của runtime Critic.
D3: tool status/booking truth KHÔNG bị Critic viết lại.
```

## C. WHAT YOU LEARN

| Năng lực | Phân biệt buộc phải hiểu |
|---|---|
| Claim/evidence support | Đo từng tuyên bố quan trọng, không chỉ có vài từ trùng tài liệu |
| Structured verdict | `{supported, unsupported_claims, evidence_ids, reason}` có schema, xử lý model output lỗi |
| Fail closed | Không có evidence phù hợp → abstain, không thử đoán từ model knowledge |
| Repair policy | Rewrite khi answer bịa; retrieval lại khi context không đủ; không loop mù |
| Loop budget | `repair_count` tăng đúng khi repair; tổng vòng ≤2 |
| Graph conditional edges | supported / repair / abstain là đường đi thực trong graph |
| Judge limits | LLM critic là phép đo nhiễu; phải test bằng examples có expected labels |

## D. DATA CONTRACT (DEMO HỌC)

```python
# PSEUDOCODE / schema ý tưởng, không phải model production hoàn chỉnh
CriticVerdict = {
    "supported": False,
    "unsupported_claims": ["Giá laser là 5 triệu"],
    "evidence_ids": [],
    "reason": "Không có giá này trong tài liệu được retrieve"
}

# state: {question, docs, draft, verdict, repair_count, final_answer}
def route_after_critic(state):
    if state["verdict"]["supported"]:
        return "finish"
    if not state["docs"] or state["repair_count"] >= 2:
        return "abstain"
    return "repair"
```

- **Không dùng substring matching làm Critic.** Chấm mức support theo claim và evidence; có thể bắt đầu bằng fixtures nhãn tay, sau đó thử LLM structured output.
- Nếu claim yêu cầu factual value từ SQL, **nguồn thật là query result có quyền** (C6), không phải tài liệu RAG bất kỳ.
- Câu chào/small-talk được D2 bypass có thể không cần evidence gate như câu nghiệp vụ. Xác định policy trước; đừng ép chào hỏi thành “không đủ bằng chứng”.
- Không dùng Critic để sửa kết quả `booking_id` hoặc `tool_result.ok` từ D3.

## E. BUILD

| Bước | Làm | Test chứng minh |
|---|---|---|
| 1 | Chuẩn bị fixtures có `draft`, evidence, expected verdict | 1 supported, 1 unsupported, 1 empty, 1 contradictory evidence |
| 2 | `critic(state)` trả structured verdict | Parse schema; error/missing result → fail-safe |
| 3 | Gắn Critic node sau Writer vào graph D1/D2 | Trace Searcher → Writer → Critic → final |
| 4 | Thêm `repair_count` + routes đúng ba nhánh | 0, 1, 2 repair có trần; không infinite loop |
| 5 | Chọn chính sách `rewrite` vs `retrieve_more` theo lỗi | Evidence đủ, draft bịa → rewrite; evidence không đủ → retrieve thêm/abstain |
| 6 | Gắn kết quả cuối vào `/v1/query` và trace C8 | Client chỉ thấy final/abstain, không trả draft bị reject |
| 7 | So với baseline A11/B3 trên tập fixed | Ghi chất lượng, latency, cost thêm; không tự khẳng định cải thiện |

## F. FAILURE CASES / TEST MATRIX

| Case | Expected |
|---|---|
| Giá/claim được nguồn hỗ trợ | `supported=True`, answer đúng nguồn, 0 repair |
| Draft tự bịa con số | Không trả draft nguyên trạng; rewrite hợp lệ hoặc abstain |
| Docs rỗng | Abstain sớm, 0 loop vô ích |
| Docs chứa hai mức giá mâu thuẫn | Ghi bất định/abstain, không chọn tùy tiện |
| Critic JSON malformed / timeout | Fail-safe; không tự hiểu là supported |
| Repair không sửa được | ≤2 lượt rồi abstain |
| API booking thất bại | Không đổi lỗi tool thành success dù Critic đánh giá chữ tốt |

## G. INTEGRATION CHECKPOINT

RAG Clinic có thêm runtime safety gate trên **câu trả lời nghiệp vụ**. Một câu tự bịa cố ý bị chặn; một câu có bằng chứng được trả; một câu evidence yếu phải abstain. Trace cho thấy `writer → critic → (finish | repair | abstain)` và không đụng đường authorization/tool execution.

## H. DEFINITION OF DONE

- Chạy được Critic trong graph thật, không chỉ một hàm đánh giá cô lập.
- Chạy fixtures ở F; mock/human label dùng làm oracle, không coi “LLM tự chấm mình tốt” là bằng chứng.
- 0 đường vòng vô hạn; không có claim unsupported bị trả về trong các fixture đã định.
- Viết bảng trade-off: tỷ lệ abstain, extra model calls, latency/cost, false reject có thể có.

## I. WHAT NOT TO BUILD / BUILD LATER

Không DSPy, không multi-agent critic debate, không NLP claim-parser tự xây, không train NLI, không dùng self-check thay security C7 hoặc HITL D5. Mở lớp judge chuyên dụng khi golden/trace cho thấy nhu cầu.

## J. PRODUCTION ANSWER / TỰ KIỂM

1. “Faithful” nhưng vẫn sai vì tài liệu cũ có thể xảy ra không?
2. Vì sao exact substring check không đủ?
3. Cách phân biệt cần rewrite với cần retrieve lại?
4. Khi nào abstain là một kết quả **đúng**?
5. Vì sao D4 runtime không thể thay A11/B3 offline eval?
