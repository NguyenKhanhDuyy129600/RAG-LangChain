# RAG Clinic — Study Handoff

> Bàn giao ngữ cảnh giữa IDE AI và ChatGPT. **Không phải nguồn sự thật mới** về tiến độ, năng lực hoặc lịch học.
> Cập nhật file này khi kết thúc một checkpoint hoặc chuyển AI; commit/push cùng code liên quan.
> Chỉ ghi điều đã xác nhận; nếu chưa biết, ghi `chưa xác minh`.

## 1. Snapshot hiện tại (2026-10-15)

- **Session vừa pass:** A9 — Quality Gate + Metadata (GATE 3/3)
- **Đã pass theo roadmap:** S0–S16, A0–A9
- **Tiếp theo:** checkpoint **AUTO_FILL_V0** (không credit session) → rồi A10
- **Code A9:** `src/ingestion/quality.py` + gate trong `dispatcher.py` sau PII; `IngestMetadata` 7 field
- **Chưa production-ready:** garble demo = `�`; chưa Auto Fill; chưa C7
- **Trạng thái nghỉ/ngày học:** `roadmap_docs/STUDY_LEDGER.txt`

## 2. Bắt đầu buổi học tiếp theo

1. `sessions/AUTO_FILL_V0.md` — đọc phần WHY / Tổng quan để phân biệt quality (A9) với cross-field.
2. Hiểu concept → đọc phần Thực hành trong cùng file → BUILD `validate_invoice`.
3. Không nhảy A10 trước khi xong (hoặc chủ đích hoãn) Auto Fill v0.
4. Kiểm tra pacing trước block nặng.

**Next first action:** đọc phần tổng quan Auto Fill; giải thích `qty×giá` lệch → `needs_review`.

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
| 2026-10-15 | Khởi tạo handoff | commit `8fd51f966` |
| 2026-10-15 | Pass GATE A9 3/3; tiếp Auto Fill v0 | roadmap + `quality.py` + UI |
