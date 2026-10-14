# RAG Clinic — Study Handoff

> Bàn giao ngữ cảnh giữa IDE AI và ChatGPT. **Không phải nguồn sự thật mới** về tiến độ, năng lực hoặc lịch học.
> Cập nhật file này khi kết thúc một checkpoint hoặc chuyển AI; commit/push cùng code liên quan.
> Chỉ ghi điều đã xác nhận; nếu chưa biết, ghi `chưa xác minh`.

## 1. Snapshot hiện tại (khởi tạo từ GitHub, 2026-10-15)

- **Repository:** `NguyenKhanhDuyy129600/RAG-LangChain`
- **Branch tham chiếu:** `main`
- **Commit đã đọc:** `8fd51f9664b11fa541484ff955e738d292e6b0f7` (`update docs brief`)
- **Session hiện tại:** A9 — Quality Gate + Metadata
- **Phase theo brief A9:** OVERVIEW; chưa BUILD (ghi nhận tại `sessions/A9/brief.md`, 2026-10-13)
- **Đã pass theo roadmap:** S0–S16, A0–A8
- **Checkpoint kế tiếp sau A9:** AUTO_FILL_V0, không tính thêm session
- **Đã đọc/hiểu A9 đến đâu:** chưa xác minh trực tiếp với người học
- **Code/test A9 hiện tại:** chưa kiểm tra trong lần tạo handoff này
- **Trạng thái nghỉ/ngày học:** xem `roadmap_docs/STUDY_LEDGER.txt` và pacing rule; không suy từ ngày commit

## 2. Bắt đầu buổi học tiếp theo

1. Đọc `roadmap_docs/ROADMAP_V2.md` để lấy tiến độ; `roadmap_docs/SYSTEM_MAP.md` để xem capability; `sessions/INDEX.md` để định vị brief.
2. Đọc `sessions/A9/brief.md` và `sessions/A9/OVERVIEW.md`; chỉ mở `IMPLEMENTATION.md` khi chuyển BUILD theo Teaching Protocol.
3. Kiểm tra commit/branch mới nhất, code và tests liên quan trước khi kết luận đã implement/test.
4. Hỏi người học đang hiểu đến đâu và vướng chỗ nào; **không** tự đánh dấu Concept Understood hoặc PASS.
5. Kiểm tra pacing trước khi mở session mới.

**Next first action:** xác nhận lại trạng thái A9 và điểm vướng hiện tại; tiếp tục từ đó, không dạy lại toàn bộ nếu đã hiểu.

## 3. Cập nhật khi chuyển AI / kết thúc checkpoint

Điền các mục dưới đây theo sự thật tại thời điểm bàn giao (không cần cập nhật từng tin nhắn).

- **Ngày / người cập nhật:**
- **Branch / commit đã push:**
- **Session / phase:** OVERVIEW | IMPLEMENTATION | BUILD | PROVE | GATE
- **Người học đã tự giải thích được:**
- **Điểm chưa hiểu / cần ôn Python:**
- **File/function đã thay đổi:**
- **Test đã chạy và kết quả thực tế:**
- **Bug, technical debt hoặc giả định chưa kiểm chứng:**
- **Việc đầu tiên của buổi tiếp theo:**
- **Điều không cần dạy lại:**
- **Nguồn xác nhận:** file, test output, commit hoặc lời xác nhận của người học

## 4. Quy tắc phối hợp

- **Nguồn sự thật:** `ROADMAP_V2.md` cho lộ trình/tiến độ; `SYSTEM_MAP.md` cho capability; `LEARNING_PROFILE.md` cho learning log; `STUDY_LEDGER.txt` cho thời gian/pacing. Handoff chỉ là bản tóm tắt có thể cũ.
- **Cách dạy:** theo `.cursor/rules/rag-clinic-teaching-v2.5.1-reviewed.mdc`: hiểu hệ trước, code Python explicit, người học tự viết glue/decision, AI review/trace.
- **Không suy diễn:** đọc brief ≠ hiểu concept; có code ≠ tested; test demo pass ≠ production-ready.
- **Thay đổi GitHub:** ưu tiên branch + Pull Request, không tự merge vào `main`.
- **IDE → ChatGPT:** push code và cập nhật handoff; gửi commit SHA hoặc tên branch để tránh đọc nhầm phiên bản.
- **ChatGPT → IDE:** nếu có PR thì IDE đọc diff/merge sau khi người học duyệt; cập nhật handoff khi trạng thái thực sự đổi.
- **Bảo mật:** không ghi API key, token, PII thật hoặc dữ liệu bệnh nhân vào handoff.

## 5. Lịch sử bàn giao

| Ngày | Thay đổi | Bằng chứng |
| --- | --- | --- |
| 2026-10-15 | Khởi tạo handoff, chưa thay đổi tiến độ học | `ROADMAP_V2.md`, `sessions/A9/brief.md`, commit `8fd51f966` |
