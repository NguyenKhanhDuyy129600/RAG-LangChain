# D2 — ADAPTIVE ROUTING: SKIP RETRIEVAL AN TOÀN · BRIEF (OPTIMIZED)

> **Đích:** Học cách quyết định khi nào **không cần** tìm tài liệu, tiết kiệm call/latency mà **không bypass các câu cần dữ liệu thật**.
> **Trước:** D1 graph, C6 vector-vs-SQL, C7 ACL, C8 tracing. **Sau:** D3 tools, D4 critic.
> **Mức học:** STANDARD có code + kiểm chứng route quality. **Không hạ thành SURFACE chỉ đọc lý thuyết.**

## A. WHY LEARN — PRODUCTION REALITY

RAG Clinic có thể gọi retriever cho mọi câu — kể cả “xin chào”. Không cần thiết. Nhưng bypass quá mạnh khiến “Giá dịch vụ laser hôm nay?” bị LLM đoán từ trí nhớ hoặc session history. Vì vậy D2 không chỉ là viết `if 'xin chào'` mà là **đặt một chính sách an toàn, đo được false bypass và chi phí**.

**Nhớ hai câu hỏi khác nhau:** C6 chọn *nguồn* (`vector`/`sql`), còn D2 quyết định *có phải lấy thêm tài liệu* cho trường hợp phù hợp hay không. Tuyệt đối không để D2 “bypass” việc phải truy vấn SQL có thẩm quyền hoặc tool side effect.

## B. SAU D2 MÀY TỰ LÀM ĐƯỢC GÌ?

1. Phân biệt **small talk, knowledge query, structured-data query, action request** và câu follow-up mơ hồ.
2. Viết `route_need_retrieval()` trả quyết định + reason (không chỉ bool mù). Mặc định **retrieve hoặc route theo source authority** khi không chắc chắn.
3. Gắn `add_conditional_edges` vào D1, chứng minh bằng spy/mock rằng nhánh bypass **không gọi Searcher**; nhánh SOP **có gọi Searcher**.
4. Tạo tập test ít nhất 12 câu có cả greeting, SOP, giá, lịch/thẻ từ SQL, follow-up “cái đó”, câu có PII, câu thiếu thông tin.
5. Đo confusion: **false bypass** = lẽ ra phải lấy dữ liệu nhưng bị skip; bypass rate, latency/cost của classifier so với call tiết kiệm được.
6. So rule-based classifier và LLM/embedding classifier nếu case thật yêu cầu; không thêm classifier phức tạp mặc định.
7. Nối quyết định vào graph/API và trace `route_reason`, **không** đưa quyền tenant hoặc nội dung PII vào log.

## C. CONNECTION MAP

```text
D1 StateGraph: Planner → D2 Decision
                      ├─ no_external_data (ví dụ greeting) → Writer (no facts)
                      └─ needs_data → source-authority C6
                                     ├─ vector SOP → Searcher → Writer
                                     └─ SQL/HIS → SQL C6 → Writer

D3 (sau): action request → tool; không coi action là câu trả lời small talk.
```

Trong demo tối thiểu, nếu graph D1 hiện chỉ có Searcher/Writer, D2 có thể dùng **hai nhánh** `search`/`write` cho greeting-vs-SOP. Với câu SQL và booking, phải **giữ C6/D3 làm nguồn xử lý**, không đẩy vào bypass Writer.

**Invariant:** “Không retrieve” chỉ hợp lý nếu câu trả lời **không cần facts từ nguồn ngoài**; history không phải nguồn sự thật cho giá/lịch hiện tại.

## D. MINIMUM TECHNICAL CORE

| Khái niệm | Phải hiểu | Khi nào không làm |
|---|---|---|
| Conditional edge | Return route label → tên node; graph gọi đúng nhánh | Không code if/else rải rác trong Writer |
| Baseline | D1 luôn retrieve → số call/latency/quality trước | Không báo tiết kiệm nếu không đo |
| Safe bypass | Greeting/thanks không cần SOP | Không bypass giá, booking, lịch hẹn, dữ liệu đổi theo ngày |
| False bypass | Mất evidence → hallucination | Không tối ưu bypass rate bằng mọi giá |
| Route uncertainty | Không chắc → đi nhánh có source/abstain | Không tin model classifier luôn đúng |
| Cost | LLM router có thể tốn hơn retrieval nó bỏ qua | Không thêm model router nếu rule đủ tốt |

*Demo học — ví dụ interface, chưa phải policy hoàn chỉnh:*

```python
def route_need_retrieval(question: str, context: dict) -> dict:
    # {"route": "bypass"|"retrieve"|"delegate", "reason": "..."}
    # "delegate" dành cho SQL C6 / tool D3 / case cần phân loại sâu hơn.
    ...

# graph.add_conditional_edges("planner", pick_edge, {...})
# Không để Writer bypass xử lý giá/lịch hiện hành.
```

## E. BUILD — THỨ TỰ TRIỂN KHAI

| Bước | Việc | PROVE |
|---|---|---|
| 1 | Lập gold intents/expected route cho ≥12 câu | Có cả greeting, SOP, giá, SQL, follow-up |
| 2 | Chọn một policy đơn giản (rule/classifier) và return reason | Các quyết định có thể debug |
| 3 | Thêm conditional edge lên graph D1 | `bypass` gọi Writer trực tiếp; `retrieve` gọi Searcher |
| 4 | Tích hợp đường structured SQL C6, không bypass database | “Lịch BN001?” route SQL, không trả lời bằng trí nhớ |
| 5 | Mock/spy số lần Searcher được gọi; test follow-up/uncertain | False bypass trên tập bắt buộc = 0 hoặc ghi nhận failure và sửa |
| 6 | Bật tracing C8: route/latency/cost | Thấy lợi ích so baseline có số liệu |
| 7 | Gắn graph chạy thật qua `/v1/query` | HTTP greeting không gọi retriever, SOP có nguồn |

## F. FAILURE CASES — BẮT BUỘC PHÂN TÍCH

- “Xin chào” → bypass; câu trả lời không chứa facts clinic.
- “Chính sách hủy lịch?” → vector SOP.
- “Giá HIFU hiện tại bao nhiêu?” → nguồn structured A5/C6; **không bypass vì history từng nói giá**.
- “Lịch hẹn BN001 ngày mai?” → SQL (và cần JWT/row policy theo C7).
- “Còn cái đó không?” sau 1 turn → thiếu ngữ cảnh: dùng session C3 để giải quyết referent, sau đó lấy nguồn thật nếu là availability/giá.
- “Đặt lịch 15h” → không tự thực hiện write ở D2; chuyển tool D3/HITL D5 khi có.
- Không biết route → ưu tiên giữ chứng cứ/abstain, không auto bypass.

## G. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

**Trước:** graph gọi Searcher cho tất cả câu. **Sau:** graph có nhánh skip hợp lý, không gọi Searcher cho small talk, vẫn lấy evidence cho SOP/giá và route SQL đúng cho dữ liệu giao dịch.

**Definition of Done:** test 12 câu có expected route, có bảng baseline-vs-router về call count/cost/latency, kiểm false bypass ở high-risk cases, và trace HTTP chứng minh conditional edge thật sự đã chạy.

## H. WHAT NOT TO BUILD / BUILD LATER

Không multi-intent taxonomy 20 nhãn, fine-tune classifier, multi-agent, không tự làm semantic router C6 lại từ đầu. Nếu chỉ vài câu chào/cảm ơn, rule đơn giản đủ; LLM router chỉ thêm khi test chỉ ra cần thiết.

## I. PRODUCTION ANSWER — TỰ KIỂM

1. D2 khác C6 ở câu hỏi thiết kế nào?
2. Câu nào được bypass an toàn? Câu nào tuyệt đối cần facts tươi mới?
3. False bypass làm hỏng hệ thống ra sao, đo thế nào?
4. Nếu dùng LLM router mất nhiều token hơn retrieval, mày chọn gì?
5. Khi follow-up dùng history C3, tại sao vẫn cần tra lại nguồn dữ liệu cho giá/lịch?
