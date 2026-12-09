# RAG Project — Learning Rules (pointer)

> **Quy tắc dạy chính thức:** `editIDE/rag-clinic-teaching-v2_REVISED.mdc` (`alwaysApply: true`)
> Rule nhịp học/pacing đã **vô hiệu** (2026-11-29, đổi thành `.txt`): `editIDE/study-pacing_REMOVED.txt`

## File liên quan

| File | Vai trò |
|------|---------|
| `editIDE/rag-clinic-teaching-v2_REVISED.mdc` | **Rule dạy học** — brief một file, explicit code, 4 trạng thái; không nhầm `ok`=ingest-ready (**dạy thế nào**) |
| `editIDE/LEARNING_RULES.md` | **Quy tắc học trong phiên** — không dump code, nấc thang gợi ý, học viên tự gõ code, kiểm tra hiểu + 3 câu hỏi cuối buổi |
| `editIDE/study-pacing_REMOVED.txt` | Rule nhịp học cũ — **đã tắt**, chỉ lưu trữ |
| `editIDE/ROADMAP_V2_REVISED.md` | **Lộ trình + lịch 6 cycle + tiến độ + Pareto 80% + electives DUY NHẤT** |
| `editIDE/LEARNING_PROFILE_REVISED.md` | Năng lực + điểm khó D1–D7 + cách giải thích hiệu quả + log quan sát (KHÔNG chứa tiến độ) |
| `sessions/INDEX.md` | Mục lục tài liệu session một file + chuỗi khóa |
| `sessions/<id>.md` | **Tài liệu học duy nhất**: WHY → kỹ thuật → BUILD → PROVE → GATE |
| `sessions/AUTO_FILL_V0.md` | Checkpoint Auto Fill; code: `sessions/invoice.py`, `sessions/test_invoice.py` |
| `frontend/learning-overview.html` | UI mirror roadmap (Pareto / tiến độ) — không ghi tiến độ riêng |

## Tóm tắt V2 (chi tiết trong rule dạy học)

1. Mỗi session: đọc **`sessions/<id>.md`** → hiểu WHY / kỹ thuật → **BUILD** → **PROVE** → **GATE**. Production ở brief, không lặp mỗi turn. Pass GATE ≠ production-ready.
2. User tự viết **decision/routing/glue**. AI được cung cấp lib-call chuẩn, ví dụ nhỏ và giải thích đầy đủ input → output; không cố tình làm user đoán API. Không dump phần decision hộ trừ khi user yêu cầu rõ hoặc đã stuck sau gợi ý.
3. Một session được nhiều khái niệm nếu cùng phục vụ 1 quyết định; không cắt vụn brief. **Brief là spec/reference, không phải văn phong trả lời** — khi user chưa hiểu, phải dịch nó thành mental model + trace cụ thể.
4. Cascade 4 tier (Gatekeeper → Fast Parser → Local DL → Paid API) là khung mặc định mọi session ingest; cost-aware mọi bước.
5. Pass session → cập nhật DUY NHẤT bảng tiến độ trong `ROADMAP_V2_REVISED.md` + log ≤3 dòng trong `LEARNING_PROFILE_REVISED.md`.
