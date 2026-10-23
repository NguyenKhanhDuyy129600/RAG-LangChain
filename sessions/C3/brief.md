# C3 — SESSION MEMORY · BRIEF (REVISED)

> **Mức học: STANDARD PRACTICAL** — không chỉ đọc concept. Không dùng số giờ để pass.
> Trước: `../C2/brief.md` · Sau: `../C4/brief.md`.
> **Đích sản phẩm:** khách hỏi nhiều lượt trong **cùng session**, bot hiểu được câu nối tiếp dựa vào lịch sử gần; 2 session khác nhau không đọc chéo lịch sử. Memory không thay thế retrieval và không phải cache.

## 1. WHY LEARN

Khách hỏi: “Gói trị mụn giá bao nhiêu?” rồi hỏi “Còn thời gian điều trị thì sao?”. Nếu mỗi request hoàn toàn độc lập, bot không biết “còn” nói về gì. Session history cung cấp ngữ cảnh hội thoại, nhưng phải được giới hạn về độ dài, bảo mật và thời gian sống.

```text
POST /v1/query {question, session_id}
         ↓
load history(session_id) → contextualize follow-up question
         ↓
retrieval với câu hỏi đã rõ ngữ cảnh → evidence → generation
         ↓
save user/assistant turn vào history(session_id)
```

## 2. MÀY HỌC ĐƯỢC GÌ?

1. **Session state vs semantic cache:** history giữ message theo session; semantic cache tái sử dụng kết quả cho truy vấn tương tự; hai mục đích khác nhau.
2. **`session_id` / thread:** liên kết các turn; cô lập mỗi phiên; hiểu rủi ro nếu chỉ tin một session ID do client tự gửi mà không có authorization (C7).
3. **History lifecycle:** load → limit/window/summarize-or-truncate → inject → generate → save; biết đâu là user turn và assistant turn.
4. **Memory ≠ retrieval:** nhớ “dịch vụ đó” để diễn giải truy vấn, nhưng vẫn phải tìm lại fact giá hiện tại từ store/SQL. Không để LLM bịa dựa trên lịch sử.
5. **Window và token budget:** `N` *turn* khác `N` *messages*; luôn có giới hạn và xử lý trường hợp follow-up trỏ vào thông tin ngoài window.
6. **In-memory vs Redis:** demo có thể memory process; muốn giữ qua restart/nhiều instance thì phải dùng shared store/Redis và TTL. Không lưu nhầm vào semantic cache key.
7. **Framework wrapper:** biết khi nào dùng `RunnableWithMessageHistory`; `LangGraph` checkpointer dành cho stateful graph ở D1, không buộc dựng graph chỉ để nhớ hội thoại.
8. **Privacy:** không đưa raw PII giữa các session; lịch sử có thời gian giữ và cơ chế xóa theo session.

## 3. MINIMUM IMPLEMENTATION (KHÔNG REBUILD RAG)

- Thêm `session_id` tùy chọn vào `/v1/query` (C1). Nếu không có, có thể coi là stateless hoặc cấp session ID theo contract rõ ràng.
- Dùng một `HistoryStore` interface với `get`, `append_turn`, `clear`; bản đơn giản có thể in-memory/Redis tùy repo đang chạy.
- Giới hạn history theo số **turn** hoặc token budget (ghi rõ cách đếm); không cố nhét toàn bộ hội thoại vào prompt.
- Với câu follow-up mơ hồ, dùng history để **contextualize query** trước retrieval, thay vì chỉ prepend history vào prompt cuối cùng.
- Save sau khi có câu trả lời thành công; khi lỗi, chọn policy có giải thích (ví dụ lưu user message hoặc không, nhưng không lưu assistant answer giả).

## 4. TEST CASE THỰC TẾ

| Case | Điều phải chứng minh |
|---|---|
| Session A: câu hỏi đầu → follow-up “dịch vụ đó” | Bot giữ đúng chủ thể bằng retrieval có nguồn |
| Session B hỏi câu khác cùng lúc | Không đọc lịch sử session A |
| History > window | Chỉ giới hạn N turn gần nhất; không làm mất nhãn role |
| Session expired/cleared | Không sử dụng lịch sử cũ |
| Restart API | Nếu dùng Redis: history theo TTL vẫn còn; nếu in-memory: nêu rõ giới hạn |
| Lịch sử chứa giá cũ, tài liệu đã đổi | Retrieval nguồn hiện hành thắng, không mù quáng tin memory |

## 5. STEP-BY-STEP BUILD

1. Thiết kế `session_id` contract; quyết định state store demo và policy TTL.
2. Tạo `HistoryStore`, kiểm tra lưu/phục hồi 2 turn độc lập.
3. Gắn logic vào C1 `query_service`, tránh sửa code retriever V1 không cần thiết.
4. Test turn 2 tham chiếu turn 1 với nguồn SOP; dùng fixture và câu hỏi cụ thể.
5. Test isolation A/B, window N, TTL/clear, error behavior.
6. Ghi trace ngắn: history used → standalone question → retrieved source → answer. Không in raw PII vào log.

## 6. PROVE / DEFINITION OF DONE

- [ ] `session_id=A` hỏi 2 lượt, lượt thứ 2 hiểu đúng tham chiếu và dẫn nguồn.
- [ ] `session_id=B` không thấy lịch sử của A.
- [ ] Window/cost policy có test; không tăng vô hạn qua nhiều turn.
- [ ] Có đường `clear_session` hoặc TTL; không lưu lịch sử vĩnh viễn không lý do.
- [ ] API C1 đã dùng memory thực, không phải script demo tách rời.
- [ ] Giải thích được memory khác cache và vì sao memory không được là nguồn fact thay retrieval.

## 7. INTEGRATION CHECKPOINT

**Trước C3:** mỗi HTTP query độc lập. **Sau C3:** RAG Clinic trả lời được follow-up trong cùng một phiên, không lẫn hai khách, lịch sử có giới hạn và điều kiện xóa. Test E2E 2 session là bằng chứng quan trọng nhất.

## 8. KHÔNG LÀM / BUILD LATER

- Không làm long-term memory, vectorized memory, agent planner, LangGraph chỉ vì thấy mới.
- Không làm auth chi tiết (C7) nhưng **ghi rõ** session ID chưa đủ xác thực quyền sở hữu; không public dữ liệu cá nhân trước C7.
- Không đưa `session history` vào semantic cache key mà không xét rủi ro dùng lại câu trả lời sai ngữ cảnh.

## 9. TỰ KIỂM

1. Vì sao semantic cache không giải quyết được câu “còn gói đó?”?
2. Vì sao lưu 5 messages không giống lưu 5 turns?
3. History giúp tạo câu hỏi tìm kiếm như thế nào, thay vì chỉ gửi cho LLM answer?
4. Điều gì xảy ra nếu 2 người dùng gửi cùng `session_id`?
5. Khi tài liệu đổi giá, bot phải tin history hay data source?
