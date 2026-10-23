# Chiến lược học tập

## Phân loại session

### 🔴 DEEP-DIVE (đào sâu, 5-8 giờ/session)

| Session | Tại sao đào sâu | Cách đào sâu |
|---|---|---|
| **A11** (Re-Eval) | JD gọi tên "offline/online eval". Điểm khác biệt fresher. | Viết golden dataset 30-50 câu, hiểu từng metric, test 2-3 judge model, so sánh. |
| **B1** (Chunking) | Cắt sai = RAG vứt đi. 80% fresher dùng default splitter. | Test 4-5 chiến lược chunking, đo Context Precision, vẽ bảng so sánh. |
| **B3** (CI Gate) | Chứng minh tư duy production. Rất ít fresher có. | Setup GitHub Actions thật, chặn merge nếu eval tụt. |
| **C7** (PII/ACL) | Enterprise bắt buộc. 90% fresher không biết. | Test 20 file PII thật, đo false positive/negative, viết policy. |
| **C8** (Resilience/Tracing) | Production không sập = phải có. | Test 3 kịch bản lỗi (timeout, rate limit, model down), viết fallback. |
| **D1** (LangGraph) | Trend 2025-2026. Hot trong JD. | Xây graph 5+ node, conditional edge, error handling, checkpoint. |
| **D5** (HITL) | 90% fresher không biết. Điểm khác biệt cực lớn. | Test 3 kịch bản approve/reject/edit, đo latency resume. |
| **Auto Fill Full** | Dự án #2 trong portfolio. | Schema 15+ field, test 20 hóa đơn thật, đo accuracy từng field. |

### 🟡 STANDARD (theo brief, 4 giờ/session)
**C1, C2, C4, C5, C6, D3, D6** (7 session)
→ Code chạy, test pass, hiểu WHY. Không làm thêm experiment.

### 🟢 SURFACE (biết concept 30 phút, không code)
**B2, D2, D4, C3** (4 session)
→ Chỉ đọc hiểu để trả lời phỏng vấn. Không code.

## Tổng số session
- DEEP-DIVE: 8
- STANDARD: 7
- SURFACE: 4
- Đã xong: A0–A10 (A10 = STANDARD)
- Còn lại: 19 session

## Deadline
- **Apply:** sau khi xong A11 + Auto Fill v0 + B1 (~3-4 tuần nữa)
- **Mục tiêu offer:** cuối tháng 12/2026

## Quy trình làm việc với AI
1. Gửi brief session + ghi rõ level (DEEP-DIVE / STANDARD / SURFACE).
2. AI điều chỉnh độ sâu theo level.
3. Nếu quên nhắc level → AI sẽ hỏi lại trước khi dạy.
4. Khi mở chat mới → gửi file này + brief session đó.

## Tiến độ (cập nhật mỗi session)
- [x] A0–A9 (done trước 2026-10-15)
- [x] A10 (STANDARD) — done 2026-10-23
- [ ] A11 (DEEP-DIVE) — next
- [ ] B1 (DEEP-DIVE)
- [ ] B2 (SURFACE)
- [ ] B3 (DEEP-DIVE)
- [ ] C1 (STANDARD)
- [ ] C2 (STANDARD)
- [ ] C3 (SURFACE)
- [ ] C4 (STANDARD)
- [ ] C5 (STANDARD)
- [ ] C6 (STANDARD)
- [ ] C7 (DEEP-DIVE)
- [ ] C8 (DEEP-DIVE)
- [ ] D1 (DEEP-DIVE)
- [ ] D2 (SURFACE)
- [ ] D3 (STANDARD)
- [ ] D4 (SURFACE)
- [ ] D5 (DEEP-DIVE)
- [ ] D6 (STANDARD)
- [ ] Auto Fill Full (DEEP-DIVE)