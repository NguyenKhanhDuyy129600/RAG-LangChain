# RAG Project — Learning Rules (pointer)

> **Quy tắc dạy chính thức cho Cursor (V2.4, từ 2026-10-07):** `.cursor/rules/rag-clinic-teaching-v2.4.mdc` (`alwaysApply: true`)

## File liên quan

| File | Vai trò |
|------|---------|
| `.cursor/rules/rag-clinic-teaching-v2.4.mdc` | **Rule Cursor V2** — protocol BRIEF → BUILD → PROVE → GATE (**dạy thế nào**) |
| `.cursor/rules/study-pacing.mdc` | **Rule nhịp học** — trần giờ, thang chặn, cơ chế bắt đầu, tái nhập (**khi nào học, bao lâu**) |
| `roadmap_docs/STUDY_LEDGER.txt` | Sổ giờ do hook `.cursor/hooks/study_clock.py` ghi (JSON trong `.txt` để không bị `.cursorignore` chặn) |
| `roadmap_docs/ROADMAP_V2.md` | **Lộ trình + lịch 6 cycle + tiến độ + Pareto 80% + electives DUY NHẤT** |
| `roadmap_docs/LEARNING_PROFILE.md` | Năng lực + điểm khó D1–D7 + cách giải thích hiệu quả + log quan sát (KHÔNG chứa tiến độ) |
| `sessions/<id>_brief.md` | Brief 6 mục của từng session — AI viết đầu mỗi session |
| `frontend/learning-overview.html` | UI mirror roadmap (Pareto / tiến độ) — không ghi tiến độ riêng |
| `roadmap_docs/RAG_roadmap_spec.md` | Spec kỹ thuật L1–L4 (tham chiếu) |
| `roadmap_docs/LEARNING_PATH.md` | Lịch sử V1 — đã thay thế, không dùng |

## Tóm tắt V2 (chi tiết trong rule Cursor)

1. Mỗi session: **BRIEF** (AI viết brief 6 mục ra disk: bài toán / vị trí cascade / decision / API surface / deliverable / 3 câu tự kiểm) → **BUILD** (user tự code, AI review) → **PROVE** (fixture thật + mini-eval before/after nếu chạm retrieval) → **GATE** (mock interview 5 câu, pass 4/5).
2. User tự viết **decision/routing/glue**. AI được cung cấp lib-call chuẩn, ví dụ nhỏ và giải thích đầy đủ input → output; không cố tình làm user đoán API. Không dump phần decision hộ trừ khi user yêu cầu rõ hoặc đã stuck sau gợi ý.
3. Một session được nhiều khái niệm nếu cùng phục vụ 1 quyết định; không cắt vụn brief. **Brief là spec/reference, không phải văn phong trả lời** — khi user chưa hiểu, phải dịch nó thành mental model + trace cụ thể.
4. Cascade 4 tier (Gatekeeper → Fast Parser → Local DL → Paid API) là khung mặc định mọi session ingest; cost-aware mọi bước.
5. Pacing chỉ chặn **heavy session/GATE** khi đúng điều kiện; không dùng rest/ca 2 để từ chối câu hỏi review, clarification hoặc meta. Pass session → cập nhật DUY NHẤT bảng tiến độ trong `ROADMAP_V2.md` + log ≤3 dòng trong `LEARNING_PROFILE.md`.
