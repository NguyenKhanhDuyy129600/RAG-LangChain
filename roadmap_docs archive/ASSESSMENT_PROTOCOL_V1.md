# Assessment Protocol V1 — Giữ kiến thức và chứng minh năng lực

> **Pilot 2 tuần**, kích hoạt theo yêu cầu user ngày 2026-10-16. Tài liệu bổ trợ cho `ROADMAP_V2.md` và teaching rule; **không** tạo phase/session core mới, không xóa PASS đã có, không đổi thứ tự khóa A→B→C→D.
> Mục tiêu: phân biệt *vừa hiểu khi được dạy* với *nhớ lâu, tự triển khai, xử lý case mới và diễn đạt kỹ thuật*. Pacing vẫn tuân theo `.cursor/rules/study-pacing.mdc`.

## 1. Bốn tầng đánh giá — giữ GATE hiện có

| Tầng | Kiểm chứng | Cách làm | Tần suất / thời lượng |
|---|---|---|---|
| 1. Session GATE | Hiểu + implemented + tested **trong scope** | Giữ OVERVIEW → IMPLEMENTATION → BUILD → PROVE → GATE; có test và giải thích lựa chọn | Cuối session; **không thêm một GATE mới** |
| 2. Delayed recall | Không nhìn brief vẫn nhớ được gì? | 1–2 câu truy hồi / trace / áp dụng, chọn chủ đề ưu tiên | 10–15 phút trong **ngày học**, lồng vào phần review hiện có |
| 3. Blind problem-solving | Tự code/debug và quyết định ở case **chưa thấy trước** | Đề mới, input/output/test và ràng buộc rõ; viết/trace/debug, đánh giá lập luận | 1 lần/tuần, 30–45 phút, **thay** một phần BUILD/ôn, không cộng tải |
| 4. Technical interview | Diễn đạt bài toán và trade-off | Interviewer hỏi, truy vấn ngược về giả định, baseline, cost, risk, test và fallback | 1 lần/2 tuần, 20–30 phút, dùng slot apply/review; phỏng vấn thật được tính thay |

**Không áp dụng cứng lịch khi bị thiếu ngủ, kiệt sức, có phỏng vấn thật hoặc `rest_day_overdue`.** LIGHT recall được phép theo pacing, blind test là HEAVY; interview dạng thi nặng cũng là HEAVY. Khi nợ bài, dời/giảm ưu tiên, **không học/thi bù gấp đôi**.

## 2. Delayed recall — chống quên thực tế

- Gợi ý các mốc `D+1 → D+3 → D+7 → D+14` sau lần học/chứng minh gần nhất. Đây là **mốc kiểm tra**, không phải bốn buổi ôn bắt buộc cho mọi mục.
- Ưu tiên kiến thức thường xuyên xuất hiện trong JD, phần từng cần AI gợi ý, phần sai trước đó, phần cần cho task tiếp theo. Mỗi lần chỉ chọn 1–3 ý đủ kiểm trong 10–15 phút.
- Trước khi gợi ý, yêu cầu user **tự giải thích/trace từ trí nhớ**; sau câu trả lời mới mở note/correct. Tránh câu hỏi lặp y nguyên fixture.
- Ví dụ: A9 — phân biệt OCR success, quality, correctness; A3 — khi **không nên** nối bảng nhiều trang; S9–S12 — lựa chọn BM25/vector/RRF/rerank cho truy vấn mới.
- Nếu không nhớ: ghi một **gap cụ thể**, giải thích lại ngắn, kiểm tra một bài tương tự ở ngày học kế; **không hủy credit session**. Không coi đọc lại notes là chứng minh đã nhớ.
- Đến hạn vào ngày nghỉ: dời đến ngày học gần nhất; không nhắn nhắc/đánh dấu fail vì chưa mở IDE.

## 3. Blind problem-solving — đo độc lập và transfer

**Quy tắc ra đề:** một case chưa gặp, nằm trong nền tảng **đã học**, có bối cảnh doanh nghiệp, input/output, constraint, một lỗi hoặc trade-off thật. Không cho gợi ý lời giải trước. Phân biệt *kiến thức chưa dạy* với *không tự giải được phần đã học*.

**Hai dạng luân phiên (mỗi tuần một bài, không phải hai bài):**
1. **Python/debug:** đọc `list[dict]`, function, type hints/Pydantic, exceptions, HTTP response, test `pytest`, code có bug; mày phải viết hoặc sửa đoạn logic thật. Chấm code và giải thích input → xử lý → output, không chấm khả năng nhớ cú pháp hiếm.
2. **System/AI:** chọn giải pháp đủ dùng cho ingest/RAG/automation theo chất lượng, cost, latency, security, maintainability, fallback; chỉ thêm code nhỏ khi có ý nghĩa.

**Bằng chứng & AI-use:**
- Được dùng tài liệu API/library để tra cú pháp, đọc traceback, chạy tests. Ghi rõ đã tra gì.
- Trong lượt blind test, AI ở vai **giám khảo**, không viết/hint logic trước khi user nộp attempt. Nếu user xin gợi ý thì chuyển sang **assisted attempt**, ghi rõ; hỗ trợ sau đó như buổi học bình thường.
- Ghi một bằng chứng ngắn: path/commit, test output, pseudocode có trace, hoặc phần giải thích nguyên văn. **Code chạy được mà user không giải thích được** thì chưa đánh giá độc lập.
- Không bắt tự viết lại logic có sẵn của thư viện nếu bài không nhằm kiểm tra Python foundation. Không dùng LeetCode nâng cao không liên quan nghề.

**Case khởi động gợi ý (KHÔNG kèm đáp án):** OCR hóa đơn trả các số tự khớp nhưng đọc sai ảnh gốc — validation PASS. Chọn cách giảm false accept cho 50 hóa đơn/ngày với ngân sách hạn chế; giải thích độ tin cậy, measurement và human review. Khi đánh giá Python, thay case này bằng một đoạn function validation mới + unit tests.

## 4. Technical interview — giao tiếp kỹ thuật

Trong 20–30 phút, phỏng vấn 1 tình huống: xác định pain + assumption → hỏi constraint → baseline/simplest solution → thiết kế → trade-off → cách chứng minh + failure/fallback. Người phỏng vấn hỏi tiếp từ câu trả lời, không ép đọc định nghĩa liên tục.

- Không đòi tên framework cụ thể nếu có giải pháp đơn giản hơn. Chấm khả năng chọn/không chọn RAG, agent hoặc workflow.
- Có thể nói **chưa biết**, nêu giả thuyết và cách kiểm chứng; không được bịa metric, khẳng định production-ready khi chưa chứng minh.
- Mock interview bằng **tiếng Việt trước**, có thể luyện nói vài thuật ngữ tiếng Anh; chưa biến thành bài thi tiếng Anh riêng.
- Nếu có buổi phỏng vấn thật trong hai tuần, ghi lesson learned (không cần ghi thông tin bí mật công ty) và **bỏ mock**.

## 5. Thang năng lực 0–3 (có bằng chứng)

Đánh giá **riêng** từng trục: (1) Python/debug, (2) Applied AI/RAG, (3) Engineering judgment, (4) Technical communication.

| Mức | Tiêu chí |
|---|---|
| **N/O** | Chưa quan sát/chưa kiểm tra; **không** tự gán thành 0 |
| **0** | Đã kiểm tra đúng scope nhưng chưa giải thích/hoàn thành được |
| **1** | Làm được khi có hướng dẫn/gợi ý quan trọng |
| **2** | Tự giải được bài đã học, code/test/giải thích khớp |
| **3** | Tự xử lý biến thể chưa thấy, nêu rủi ro và trade-off hợp lý, có cách kiểm chứng |

- Không cộng thành một điểm tổng để kết luận “đủ đi làm”. Điểm cần **evidence + ngày**; score tự đánh giá chỉ là giả thuyết.
- Lựa chọn kỹ thuật sai nhưng nêu giả định và biết kiểm chứng có thể cho điểm lập luận; code chạy nhưng bỏ lỗi nghiệp vụ nghiêm trọng không đạt mức độc lập.
- Không trộn bốn trục này với bốn trạng thái `Concept / Implemented / Tested / Production-ready` của `SYSTEM_MAP.md`; điểm 3 **không** có nghĩa production-ready.
- Không reset PASS của S0–S16/A0–A9; nếu quên, log `needs_review` ở đây, không sửa lịch sử.

## 6. Log tối giản và vòng phản hồi

Ghi **chỉ sau hoạt động kiểm tra thật** tại `roadmap_docs/ASSESSMENT_LOG.md`: ngày, chủ đề, tầng, điểm theo trục có quan sát, mức hỗ trợ, một bằng chứng, một gap và hành động kế tiếp. Không suy diễn từ việc đọc brief, AI đã tạo code, hoặc user nói “em hiểu”.

Cuối mỗi **2 tuần**, hỏi:
1. Recall không nhìn notes có cải thiện không?
2. Trong blind test, user có tự code/debug hơn không?
3. Có giải thích được decision/trade-off rõ hơn không?
4. Tải học có làm chậm build/apply hoặc tăng mệt mỏi không?

Nếu (4) xấu: **giảm số bài trước khi tăng cường độ**. Nếu vẫn không có evidence sau hai tuần, điều chỉnh dạng đề, không xây dashboard, không thêm tool mới.

### Áp dụng lần đầu

- Bắt đầu bằng một **baseline ngắn** dựa trên các chủ đề đã pass (A3–A9, retrieval S9–S12), không coi từng PASS cũ là đã recall độc lập.
- Không chặn checkpoint Auto Fill v0/A10 vì chưa làm baseline. **Không ép mở buổi thi trong ngày chỉ đang planning.**
- Duy trì CV/apply song song với build; bài kiểm tra phục vụ năng lực đi làm chứ không trở thành điều kiện trì hoãn nộp CV.
