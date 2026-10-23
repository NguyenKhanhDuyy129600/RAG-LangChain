# D1 — LANGGRAPH FOUNDATION: STATE, NODE, CHECKPOINT · BRIEF (OPTIMIZED)

> **Đích:** Hiểu khi nào cần graph và tự nối RAG Clinic vào một `StateGraph` có state/checkpoint, xử lý node failure minh bạch. **Không đo độ sâu bằng số node**.
> **Trước:** C3 session history, C8 resilience/tracing. **Sau:** D2 conditional retrieval, D3 tools, D4 critic, D5 HITL.
> **Mức học:** DEEP-DIVE ở **state semantics + failure handling + checkpoint evidence**, không phải số lượng node.

## A. WHY LEARN — PRODUCTION REALITY

Một RAG chain `question → retrieve → LLM` đã có thể đủ cho hỏi đáp SOP. Đừng dùng LangGraph chỉ để tạo năm hộp cho đẹp. Graph có ý nghĩa khi cần **nhiều bước có trạng thái, branching, pause/resume hoặc tool side effects**. Trong Clinic, D1 tạo nền để D2/D3/D5 cắm tiếp mà không viết lại toàn bộ pipeline.

**Câu hỏi bắt buộc trước khi build:** với use case nào trong Clinic một chain đơn giản không còn đủ? Nếu chưa có case thật, học `StateGraph` như một **demo kiến trúc**, không tuyên bố graph tốt hơn production chain hiện tại.

## B. SAU D1 MÀY TỰ LÀM ĐƯỢC GÌ?

1. Phân biệt **state, node, edge, partial state update, checkpointer**, và luồng `invoke` trên graph.
2. Thiết kế `AgentState` tối thiểu rõ type, nhận `question` và `thread_id` trong `config`; node trả partial updates, không mutate state toàn cục tùy tiện.
3. Dựng graph 3 node có chủ đích `Planner → Searcher → Writer` hoặc giản lược planner nếu plan không mang giá trị; Searcher **tái sử dụng retriever B2**; Writer dùng LLM hiện có và citations.
4. Khi Searcher lỗi, graph **không âm thầm biến `docs=[]` thành câu trả lời chắc chắn**: state ghi `retrieval_status=failed`, `error_kind`; Writer abstain hoặc đưa kết quả dự phòng hợp lệ theo C8.
5. Compile graph với checkpointer demo; đọc state theo `thread_id`, xác nhận các phiên không rò state. Hiểu **hai lần gọi cùng `thread_id` không tự động chứng minh resume giữa node**.
6. Phân biệt state checkpoint với history hội thoại C3: muốn turn 2 tham chiếu turn 1, state phải có `messages`/history được cập nhật hoặc nối C3; không tự mặc định giữ câu hỏi cũ.
7. Nếu cần demo resume kỹ thuật, dùng điểm dừng kiểm soát hoặc interrupt phù hợp với phiên bản LangGraph đã pin, ghi trace **pause → persisted state → continue**. Đây là cơ chế, chưa phải workflow bác sĩ approve D5.
8. Trace mỗi node theo request ID, không log PII thô từ C7.

## C. CONNECTION MAP — KHÔNG LẤN SESSION SAU

```text
C1 /v1/query + C3 session context + C7 principal
     └── D1: StateGraph
           START → Planner → Searcher → Writer → END
                    (nếu Searcher fail: status=failed → Writer abstain)
                          └── Checkpointer theo thread_id

D2 bổ sung: conditional edges để skip Searcher
D3 bổ sung: tool node / side effects (booking)
D4 bổ sung: critic / groundedness loop
D5 bổ sung: HITL interrupt, approval, resume
```

**Invariant:** Graph là kiến trúc điều phối; nó không tự làm retrieval tốt hơn, không thay access control và không biến câu trả lời không có bằng chứng thành đúng.

## D. MINIMUM TECHNICAL CORE

| Kỹ năng | Cần hiểu thật | Phân biệt |
|---|---|---|
| `TypedDict` state | Field bắt buộc/tùy chọn, output node là partial updates | Không dùng global variables |
| Node & edge | Node làm việc; edge điều phối | Không lập graph chỉ vì “5+ node” |
| Reducer/messages | Nếu muốn append lịch sử, cần semantics cộng dồn phù hợp | State mới không tự là chat history |
| Checkpointer | `thread_id`, snapshot state, persistence scope | `MemorySaver` local/in-process ≠ DB prod |
| Failure | Cập nhật `retrieval_status`, trả lỗi có cấu trúc hoặc abstain | `docs=[]` (không tìm thấy) khác dependency fail |
| Observability | Trace node entry/exit, request ID, trạng thái | Trace không phải eval faithfulness |

*Demo học — skeleton tối thiểu; tùy version LangGraph chỉnh import/checkpointer:*

```python
from typing import TypedDict, NotRequired
from langgraph.graph import StateGraph, START, END

class AgentState(TypedDict):
    question: str
    docs: NotRequired[list]
    answer: NotRequired[str]
    retrieval_status: NotRequired[str]
    error_kind: NotRequired[str]

# planner / searcher / writer nhận state, trả dict partial update.
# Searcher: success/docs-empty/failure phải có trạng thái phân biệt.
# StateGraph(...) → add_node(...), add_edge(...) → compile(checkpointer=...)
```

Không dùng substring matching giữa answer và docs để gọi là “faithfulness”; D4 mới học đánh giá groundedness và abstention logic sâu.

## E. BUILD — THỨ TỰ TRIỂN KHAI

| Bước | Việc | PROVE |
|---|---|---|
| 1 | So flow chain hiện tại với graph: chỉ ra feature trong D2–D5 đòi state/branching | Viết 3–5 dòng trade-off trước khi code |
| 2 | `AgentState` + 3 node trả partial update | Unit test mỗi node bằng data synthetic |
| 3 | Searcher bọc retriever B2, Writer bám docs | Câu SOP có docs/citations từ Chroma |
| 4 | Build graph/compile + invoke | Trace thứ tự node và output đầy đủ |
| 5 | Chặn hallucination khi search fail/no evidence bằng status | Searcher raise giả lập → answer không bịa |
| 6 | Checkpointer và test 2 thread độc lập | `get_state` cho từng thread khác nhau |
| 7 | Demo điểm dừng/resume theo cơ chế thật (nếu phù hợp phiên bản) | Có snapshot trước resume và node còn lại chạy sau resume |
| 8 | Bọc graph vào flow `/v1/query` có flag/cấu hình | API sử dụng graph thật, có thể bật lại chain để so sánh |

## F. FAILURE / RECOVERY CASES

- Searcher có 0 docs vì **không có thông tin** → `status=no_evidence`, không giống `status=dependency_error` do Chroma down.
- Planner output rỗng hoặc quá dài → fallback plan tối thiểu; không tạo loop vô hạn.
- Node writer trả lỗi model → C8 retry/fallback/unavailable; graph không xóa lỗi rồi trả lời tự tin.
- Hai `thread_id` khác nhau → không thấy state của nhau; cùng thread cần khai báo cách cập nhật `messages` nếu muốn multi-turn.
- Checkpointer memory mất khi process restart: chỉ demo; không được ghi production-ready.
- `invoke` turn 2 cùng thread ≠ test *resume suspended execution*. Bài test resume phải có điểm dừng và tiếp tục đúng phiên bản API.

## G. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

**Trước:** API gọi chain tuần tự. **Sau:** có đường query đi qua graph rõ nodes/state, trạng thái lỗi không bị giấu, checkpoint quan sát được; vẫn dùng cùng index, retrieval/ACL đã có.

**Definition of Done:** demo một SOP query qua HTTP vào graph, trace đúng thứ tự; mock Searcher failure được xử lý minh bạch; 2 threads độc lập; checkpoint có dữ liệu; giải thích chain-vs-graph; nếu tuyên bố “resume” thì phải có log pause/resume thật.

## H. WHAT NOT TO BUILD / BUILD LATER

Không Router D2, critic D4, booking D3, approval D5, CrewAI hay multi-agent. Nếu chain vẫn đáp ứng toàn bộ yêu cầu, **đừng đổi production sang graph chỉ vì đã học framework**. Production checkpointer/persistent state là giai đoạn triển khai sau, không coi `MemorySaver` là bền vững.

## I. PRODUCTION ANSWER — TỰ KIỂM

1. Khi nào nên dùng chain đơn giản thay graph?
2. Node trả partial update có lợi gì? Không có reducer thì history append thế nào?
3. Phân biệt 0 documents với Chroma down.
4. `get_state` cùng `thread_id` chứng minh điều gì? Chưa chứng minh điều gì về resume?
5. D2, D4, D5 thêm gì mà D1 chưa làm?
