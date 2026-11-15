# RAG Clinic — Hồ sơ học tập

> **Phạm vi file này:** chứa (1) năng lực đã thể hiện, (2) điểm khó D1–D7, (3) cách giải thích đã chứng minh hiệu quả với user, (4) log quan sát, (5) ghi chú kỹ thuật. Không chứa tiến độ session.
> **Tiến độ + checklist session + Pareto 80% + electives:** duy nhất trong `ROADMAP_V2.md`.
> **UI mirror:** `frontend/learning-overview.html` (không ghi tiến độ riêng).
> **Cách dạy + chuẩn pass:** duy nhất trong `.cursor/rules/rag-clinic-teaching-v2.5.1-reviewed.mdc`.
> Fixture: xem `data/raw/FIXTURE_MANIFEST.md`.

---

## Mục tiêu học tập cố định

- Học để ứng tuyển vị trí Enterprise AI Engineer / AI Solution Engineer: hiểu bài toán doanh nghiệp, luồng dữ liệu và ràng buộc hệ thống; tự chọn giải pháp, triển khai, kiểm thử, đo chất lượng và giải thích trade-off.
- Mỗi bài PII phải nối với một ca sử dụng và điểm tích hợp thật trong RAG Clinic; bài tập nhỏ chỉ là công cụ luyện một kỹ năng, không tự chứng minh năng lực xử lý hệ thống.
- Khi đánh giá, tách rõ concept / implemented / tested / production-ready; không chấm pass chỉ vì code chạy hoặc fixture đơn lẻ PASS.

## Năng lực đã thể hiện

- Mô tả được pipeline tổng quát: PDF → Markdown → chunk theo header → embedding → store → BM25 + vector → RRF/top 5 → prompt/LLM → answer.
- Hiểu vai trò cấp hệ thống của BM25, vector search, hybrid retrieval và `rrf_fuse`.
- Probe PDF 3 loài (digital/scan/form), route layout 2 cột → Docling (PDF.1–PDF.2 = A1–A2).
- A0 (học lại): thác nước 4 tier; form skip vì widget; bảng bỏ T1 vì chưa kiểm 2D (A3); T3 chỉ khi Docling đã chạy mà gate fail — scan = ocr-stub, không phải T3.
- A3: PDF bảng → DataFrame (`lines`+`to_pandas`/`concat`, không viền → Docling `export_to_dataframe`); ô vàng Laser/HIFU Body; không dán markdown string.
- A4: HTML/DOCX/XLSX → cùng DataFrame; chọn bảng bằng tín hiệu (không chỉ "Laser"); DOCX `iter_inner_content` + helper thay `to_pandas`; Excel `header=k` theo file (fixture k=1); lệch giá PDF/Excel = A5.
- Có thể đọc `def`, `return`, `for`, `dict` khi đơn giản.

## Điểm khó đang theo dõi

| Mã | Điểm khó | Bằng chứng | Mức hiện tại | Can thiệp mặc định |
|---|---|---|---|---|
| D1 | Không rõ input từ đâu/kiểu gì | User chọn gặp cả A–C | Cao | Yêu cầu chỉ nguồn gọi và một input cụ thể |
| D2 | Mất dấu biến đổi bên trong hàm | 2026-07-27: nắm RRF = 2 ranked list → cộng điểm theo rank → cắt `top_n`; còn dễ nhầm "tổng chunk" lúc đầu | Thấp–TB | Nhắc: input = 2 list xếp hạng, không phải 1 bag |
| D3 | Không rõ output sang hàm nào | User chọn gặp cả A–C | Cao | Nối output với call site kế tiếp |
| D4 | Loạn với `if`/`for` lồng | User xác nhận thường gặp | Cao | Tách từng tầng, trace một nhánh/lần |
| D5 | Phải tra cú pháp liên tục | User xác nhận | Trung bình | Chỉ dạy P đúng cú pháp đang chặn flow |
| D6 | Khó nhận ra mình chưa biết gì | User nêu "mù không rõ mình không rõ" | Cao | Cho **bức tranh lớn trước**, sau đó liệt kê các mảnh bắt buộc + phản ví dụ; brief là reference, không đọc nguyên spec thay cho giải thích |
| D7 | Nguy cơ phụ thuộc gợi ý AI | Đã từng bỏ tự viết flow; muốn tự suy luận | Cao | AI **dạy đủ mental model/API trước**; sau đó user paraphrase/trace và tự viết decision. Không chống phụ thuộc bằng cách giấu thông tin hoặc bắt đoán API |

---

## Cách giải thích đã xác nhận là hiệu quả với user

Khi user chưa hiểu một khái niệm hoặc brief kỹ thuật, cách hiệu quả nhất là:

1. **Nói mục tiêu bằng tiếng thường trước:** “Rốt cuộc A3 đang bắt mày làm gì?”
2. **Vẽ bức tranh lớn / pipeline** trước khi đi vào API.
3. Trace **một dữ liệu cụ thể** xuyên suốt: input → object → method → output → bước kế tiếp.
4. Sau đó mới tách **các case/failure mode** và giải thích vì sao mỗi case dùng nhánh khác.
5. Dùng đối chiếu rõ: **“Không phải X; chính xác là Y.”**
6. Với class/object/method, luôn nói rõ loại nào là **class / instance / method / return type**.
7. Với code, ưu tiên trace giá trị và kiểu dữ liệu qua từng dòng hơn là mô tả cú pháp chung.
8. Chỉ sau khi đã giải thích đủ mới yêu cầu user **nói lại bằng lời của mình** hoặc tự code phần decision.
9. User thích sơ đồ ASCII và ví dụ thực tế; không thích câu trả lời nén nhiều thuật ngữ/noun phrase.
10. Góc nhìn interview/production chỉ thêm khi nó giúp hiểu quyết định; không nhồi vào mọi câu hỏi API nhỏ.

**Anti-pattern đã xác nhận:** paraphrase nguyên brief; trả lời kiểu checklist thuật ngữ; ép mọi vấn đề vào “3 phần ≤5 dòng”; hỏi Socratic trước khi user có đủ mental model.

---

## Log quan sát

### 2026-10-07 — A6 nhận: noise lặp = nền retrieval

- User chốt: bỏ footer/nav lặp **không** vì dung lượng — vì nhiễu làm chunk giống nhau, che signal nội dung → hỏng retrieve. Liên quan nhiều khía cạnh (chunk, embed, eval, “bot trả rác”).
- Kiểm khi GATE/A9/A11: before/after clean có số; hỏi lại “vì sao lọc” ≠ “tiết kiệm token”.

### 2026-10-07 — EXPLICIT CODE FIRST (siết teaching rule)

- User: bản `drop_repeated_lines` dài (for/if/set/add/append + comment bước) nhìn một cái hiểu; comprehension/one-liner của AI làm “cao siêu”, không debug được.
- Đã ghi cứng §2b trong `rag-clinic-teaching-v2.4.mdc`: explicit trước; rút gọn chỉ sau khi đã hiểu, và phải nói rõ là bản gọn của cùng logic. Ưu tiên: hiểu + tự debug > ngắn/đẹp.

### 2026-10-09 — Teaching V2.5

- Bỏ ép invariant-first, PROVE ≥2 failure, GATE 5×4/5. Production chỉ cấp session. Bốn trạng thái tách (concept / implemented / tested / production-ready). Map: `SYSTEM_MAP.md`. Không skill riêng — lỗi “không thấy hệ” đã nằm trong overview + map.

### 2026-10-12 — Production Gap Audit (minimal)

- Audit P0/P1 không thêm session. Patch: A7 CER đồng bộ brief; Auto Fill v0 learning objectives (cross-field); A9 concept extraction≠correctness; D3/D5/D6 safety tối thiểu. Timeline: +0 session; Auto Fill v0 build có thể +0.5–1 ngày nếu chưa ước.

### 2026-10-12 — Chốt thứ tự + brief Auto Fill v0

- AI tự quyết: **A8 → A9 → Auto Fill v0** (PII trước quality trước cross-field). A8 kéo vào cycle 1; cycle 2 bỏ A8 trùng.
- Thêm `sessions/AUTO_FILL_V0_{brief,OVERVIEW,IMPLEMENTATION}.md` — checkpoint build, **không** dòng pass session / không +1 session core.

### 2026-10-12 — Pacing: nghỉ sau 5 ngày nặng

- User chốt: chuỗi nặng trước khi `rest_day_overdue` = **5 ngày** (không còn 4). Hook `max_heavy_streak_before_rest` + rule `study-pacing` + UI.

### 2026-10-15 — Pass 💻 A9 Quality Gate + Metadata (GATE 3/3)
- `quality_check` + `IngestMetadata` sau PII; file sạch pass có meta. Hiểu A8≠A9; pass A9 ≠ cross-field hóa đơn.
- Heuristic đầu đếm dấu câu → false positive SOP; siết garble = `�`. Chưa production-ready. Tiếp: Auto Fill v0.

### 2026-10-13 — Pass 💻 A8 PII Gate (GATE 3/3)
- Presidio + `pii_skip_result` trước wr_md; phiếu skip / text sạch pass. Hiểu A8≠C7; ok OCR ≠ pass PII; phải có text mới soi.
- Lệch lúc đầu: tưởng lọc trước khi có chữ “tiện hơn”; tự sửa. Policy demo bỏ PERSON (NER en bắt nhầm tiếng Việt). Chưa production-ready.

### 2026-10-12 — Pass 💻 A7 OCR & Unicode (mock 4/5)

- BUILD: `ocr.py` (`to_nfc`, `ocr_scan`, `cer_against_gold`) + nhánh scan dispatcher. CER lab tách khỏi `ok`.
- GATE 4/5: scan≠digital; CER 0/0.4 + không gold; CER≠ok. Trừ nhẹ vì câu `ok`/NFC–embed nói tắt (đã siết ở tái nhập).
- Session tiếp: A8 PII Gate. Pass ≠ production-ready.

### 2026-10-11 — Lịch sổ: rest ≠ gap

- `kind: rest` = nghỉ **có kế hoạch** (thường 1 ngày sau chuỗi nặng) → UI hồng.
- `kind: gap` / không có ngày học = **bỏ học** (leo núi, bận, skip) → UI đỏ.
- Cấm ghi nhầm ngày bỏ học thành `rest`. User chốt 2026-10-11.

### 2026-10-09 — Teaching V2.5.1

- Rule chính thức: `rag-clinic-teaching-v2.5.1-reviewed.mdc`. Thêm: không tổng quát hóa routing; đã đọc ≠ đã hiểu; `ok` ≠ ingest-ready; sơ đồ local được giữ trên SYSTEM_MAP.

### 2026-10-09 — Brief 2 tầng (OVERVIEW / IMPLEMENTATION)

- User: brief một khối (kể cả “bức tranh lớn”) vẫn khó bao quát; cần hiểu hệ + production + bài nào học gì **trước** code. A7 tách `A7_OVERVIEW.md` + `A7_IMPLEMENTATION.md`; protocol V2.4 BRIEF đổi 2 tầng.

### 2026-10-08 — Pass 💻 A6 Noise & Cleaning (mock 5/5)

- BUILD: Counter footer (exact); HTML decompose+markdownify; fix MD heading. Footer động = limitation/Build Later (không hard-code Trang X/X).
- GATE 5/5: nhiễu retrieve; exact vs near-dup; decompose vs get_text; heading signal; watermark digital ≠ scan (A7). Session tiếp: A7.

### 2026-10-07 — Pass 💻 A5 Data vs Knowledge (mock 5/5)

- BUILD: `price_routing.py` — Excel/CSV, `lookup_price`, `records_to_documents`. PROVE: Laser 4800000; Meso sheet `Da_ngung_ban`; BOM `utf-8` vs `utf-8-sig`. Không làm keyword router (C6).
- GATE 5/5: fact → lookup; diễn đạt → embed; giá không lấy từ chunk. Session tiếp: A6.

### 2026-10-07 — Teaching v2.4 (siết diễn đạt)

- v2.3 xóa: WHY→PRODUCTION + I/F/P + progressive cắt nhỏ mọi turn → dạy vòng (A5). Thay `rag-clinic-teaching-v2.4.mdc`: chốt invariant 1 câu trước; I/F/P chỉ khi fixture/user hỏi prod.
- A5 invariant chốt: có cột/field authority → lookup; không có → semantic. Brief A5 sửa theo schema, không gắn HIFU=semantic theo wording.

### 2026-10-06 — Pass 💻 A4 Tables II (mock 4/5)

- PROVE 3/3 (HTML Laser 4.500.000; DOCX Tuần/Liều; XLSX 4800000). User bắt đúng: `header=1` chỉ đúng fixture, production = chọn `k` theo file.
- Siết dạy: WHY-TO-PRODUCTION-FIRST; không bán tham số fixture như luật chung. Session tiếp: A5.

### 2026-09-30 (đêm) — Luật 2 ca + ảnh vận động

- User yêu cầu: học 2 ca, giữa ca chạy/bơi, **có ảnh chứng minh mới mở ca 2**. Đã ghi cứng vào `study-pacing` + config sổ giờ.

- Chẩn đoán từ log: 9 ngày học liên tục 0 nghỉ → 08-17 chạy 2 session + 2 lần viết lại spec → **44 ngày sập**. Tốc độ lúc chạy 1 session/ngày (đủ nhanh); nút thắt là **tính liên tục**, không phải tốc độ. Hai lần reset credit là driver burnout ngang việc học nhiều.
- Đã dựng: rule `study-pacing.mdc` (thang chặn 4 mức, GATE không cuối block, cấm 2 ⭐ liền, cấm bù giờ, giao thức tái nhập ≥2 ngày), hook `study_clock.py` + sổ `STUDY_LEDGER.txt`, lịch **6 cycle / 12 tuần** trong roadmap (không cắt session, chỉ xếp lại). Thí nghiệm tăng trần giờ 240'→300'→360' phải đủ 4 điều kiện đo.
- Dấu hiệu tuột đã quan sát được: **lỗi gõ tăng** (sạch 3:35 → nhiều lỗi 4:45–4:53), **đi viết lại roadmap khi lo** (08-14, 08-17). User mô tả pha sập: nằm cả ngày, mất cảm hứng dù vẫn muốn có việc, bỏ ăn/tắm — ghi vào `study-pacing` mức 3 khi chớm.

### 2026-09-30 — Đồng bộ hệ thống kiến thức (Pareto + elective)

- Ghi **Pareto 80%** + elective **Query transforms** (trigger sau B2) vào `ROADMAP_V2.md`; UI `frontend/learning-overview.html` mirror.
- Siết cascade Tier 1: bỏ camelot/tabula khỏi xương sống (khớp A3 THỰC-TẾ-FIRST). Session tiếp vẫn A4.

### 2026-08-17 (tối) — Pass 💻 A3 Tables I (mock 4/5)

- 3/3 ô vàng; `concat` = list DataFrame, không dán markdown. GATE siết: T3 = Docling fail, không phải bảng phức tạp; case 2 = **A10**.
- Dispatcher chưa cắm `extract_pdf_tables`. Session tiếp: A4.

### 2026-08-17 (tối) — Case 2 bảng PDF ghi vào spec A10

- User lo “để sau = không bao giờ dạy”. Đã ghi bắt buộc vào A10: không concat mù; hai bảng cùng cột khác caption phải tách. A3 vẫn chỉ stitch một bảng.

### 2026-08-17 (tối) — Pass 💻 A0 học lại (mock 4/5)

- 7/7 routing; bảng: T1 chạy được nhưng không dùng (chưa A3/DataFrame). GATE siết: T3 ≠ scan; gần T3 = brochure/bảng giá (đã Docling).
- Scan = T2 `ocr-stub`, không gọi converter.convert. Session tiếp: A3.

### 2026-08-17 — User học lại từ A0

- User yêu cầu bắt đầu lại từ A0 (Cascade Skeleton), không tiếp A3. Credit pass 2026-08-16 tạm không tính.
- Brief viết lại theo THỰC-TẾ-FIRST; `dispatch_pdf` viết lại, không copy `dispatcher.py` cũ.

### 2026-08-17 — SỬA ĐỔI LỚN: THỰC-TẾ-FIRST (user yêu cầu gắt)

- User phản ứng mạnh giữa A3: AI bắt code tay `"|".join` markdown table trong khi lib có sẵn (`to_pandas`, `pd.concat`, `to_markdown`) — vi phạm "học thực tế, cách phổ biến doanh nghiệp".
- Đã sửa: rule thêm mục THỰC-TẾ-FIRST (lib chuẩn trước, user chỉ viết quyết định, khung dạy 3 phần ngắn); roadmap thêm "Spec chi tiết session" cho A3–D6 (lib cụ thể + giới hạn từng session, cấm AI gen ngoài spec).
- `tables.py` viết lại bằng pandas/Docling dataframe. A3 còn PROVE+GATE.

### 2026-08-16 (tối) — Pass 💻 A0 Cascade Skeleton (mock 4/5)

- 7/7 routing: form/broken T0; scan ocr-stub; digital T1 hoặc T2; brochure picture-text → Docling `ok=True`; bảng `find_tables` bỏ T1, species vẫn digital.
- GATE siết: đơn vị escalate = **trang**, không phải `$/sec`; form skip còn vì chữ nằm widget, không chỉ “PII”.
- D4: thác nước early-return ổn hơn switch 1 loài = 1 parser. Session tiếp: A3 Tables I.

### 2026-08-16 — KÍCH HOẠT V2: tái cấu trúc lộ trình + teaching protocol

- Audit độc lập theo yêu cầu user: eval không được dùng làm thước đo trong L2P; tổ chức theo format gây lặp (bảng ×5, long-doc ×5); cascade dạy cuối thay vì đầu; rule dạy mô tả nghi thức thay vì nội dung bắt buộc → user phải tự hỏi lại.
- Đã chuyển: `LEARNING_PATH.md` → `ROADMAP_V2.md` (63 session còn lại → 27 core + electives). Rule v1 + bilingual → `.txt` (vô hiệu). Protocol mới: BRIEF → BUILD → PROVE → GATE, brief lưu `sessions/<id>_brief.md`.
- Credit giữ nguyên: S0–S16, PDF.1 = A1, PDF.2 = A2.
- **Session tiếp: A0 — Cascade Skeleton** (refactor probe + layout đã có vào dispatcher 4 tier).

### 2026-08-15 (tối) — Pass 💻 PDF.2 Layout & Reading Order (mock 4/5)

- 2 cột: `get_text()` có chữ ≠ reading order; 4LLM trái rồi phải. Brochure: Digital + cửa `picture text` → Docling tách 3 ô (đã chạy).
- Không XY-Cut tay. Hai cửa Docling: `find_tables` (bảng, bỏ 4LLM) vs cửa 4LLM fail (layout).
- Q3 siết: Docling **rẻ/local trước paid**; không phải lúc nào nhanh hơn LlamaParse; infographic/hybrid không phải "Docling luôn đỉnh".
- Q5: PII cửa 4LLM OK ≠ consult — ACL nội bộ (PDF.7 cũ → A8 mới).

### 2026-08-14 (chiều) — Pass 💻 PDF.1 Anatomy & Probe (mock 4/5)

- 3 loài: Digital / Scan / Form. Probe: `get_fields()` trước, rồi chữ, rồi ảnh. `PdfReader` trong `try` → file hỏng `Chặn`.
- BBox: `extract_text()` phẳng hóa theo hàng ngang → 2 cột dính giá. Digital ≠ được embed.
- Q3 siết: phiếu scan OCR + ACL hồ sơ nội bộ; **không** index bot tư vấn (mask PII không phải vé).

### 2026-08-14 (chiều) — Long document mọi format + cascade cost

User: tài liệu thực tế dài (>50 trang), không vài trang. Mọi format cần session Long. Hỏi: có cách 1 file nhiều kỹ thuật theo trang, chỉ trả phí trang cần?

Đã thêm (V1): PDF.9, HTML.5, DOCX.5, XLSX.4, TXT.3. Kỹ thuật: **per-unit cascade** (trang/section/sheet). *(V2 gộp cả 5 vào A10.)* Fixture dài tạo khi tới session.

### 2026-08-14 (chiều) — Generate corpus fixture L2P (24 file mới)

User yêu cầu tạo đủ file thực tế trước khi học PDF lại. Generator: `scripts/generate_l2p_fixtures.py`. Manifest: `data/raw/FIXTURE_MANIFEST.md`.

Đã verify: scan = 0 text; form = 7 field, body không có tên/SĐT; 2 cột dính 8.900.000 cạnh 4.500.000; infographic copy mất giá; hybrid OCR layer ra 9.999.000 / 1.000.

### 2026-08-14 (chiều) — ĐIỀU CHỈNH CẤU TRÚC LỚN: L2P 6 bước → ~37 sessions

**User feedback:** "TÔI KHÔNG CẦN HỌC NHANH, Tôi cần hiểu được thực tế."

**Thay đổi (V1):** PDF 1→8 sessions, HTML 1→4, DOCX 1→4, Spreadsheet 1→3, Plain Text 1→2, Integration +2. Tổng L2P: 6 bước → ~37 sessions. *(V2 sau đó gộp theo lớp bài toán còn 12 slot Phase A.)*

**Reset:** 1a-PDF ✓ cũ không tính — học lại từ **PDF.1 (Anatomy & Probe)**.

### 2026-08-14 (sáng) — (Cũ) Pass 💻 1a-PDF — ĐÃ RESET

- Probe: nổ → Chặn; 0 chữ → OCR; có chữ → PyPDF + cache. `lv1-basic` cặp giá cùng dòng → không LlamaParse.
- Scan khách / phiếu Lan → hồ sơ, không bot tư vấn. Hóa đơn giấy → nội bộ; Tesseract trước, tiền sai mới trả phí. Embed số sai = bot sai.
- User: đừng hỏi câu "rác có embed không" — coi là căn bản. Mock sau siết chỗ hay nhầm (đích lưu, cửa, cost).

### 2026-08-13 — Bổ sung corpus `data/raw` cho L2P-1a (sát thực tế)

User yêu cầu thiết kế file còn thiếu, không học tiếp khi corpus lệch. Đã thêm 4 file (giữ nguyên file bẫy / format đã có):

| File | Vai trò học |
|---|---|
| `clinic_bang_gia_dich_vu.xlsx` | nguồn giá kế toán (nhiều sheet, HIFU không giảm Diamond, Meso Premium ngừng bán) |
| `clinic_pms_export_gia.csv` | export PMS, cột khác Excel, UTF-8 BOM |
| `clinic_phieu_dong_thuan_hifu_mau.pdf` | mẫu máy tính, **copy được** → PyPDF FREE |
| `clinic_phieu_dong_thuan_hifu_scan.pdf` | phiếu đã ký, **0 text layer** → OCR |

Cố ý lệch nguồn (thực tế clinic): Laser Excel 4.800.000 vs cẩm nang PDF 4.500.000; Meso Premium còn trong PDF, sheet `Da_ngung_ban` thì ngừng. Generator: `scripts/generate_l2p1a_clinic_docs.py`.

### 2026-08-13 — THAY ĐỔI LỚN: Học để giải quyết bài toán thực tế

- **User yêu cầu:** KHÔNG học vẹt. Phải học để VẬN DỤNG ĐƯỢC vào doanh nghiệp.
- **Cụ thể:** biết khi nào FREE / TRẢ PHÍ / OCR; hiểu VÌ SAO; giải được bài "100 file, ingest tiết kiệm nhất".

### 2026-08-13 — L2P-1a: dạy từng định dạng, không lướt luồng chính

- User: parse file phức tạp (DOCX bảng rơi cuối file vì `paragraphs` rồi mới `tables`) → AI phải dạy từng format phổ biến doanh nghiệp, không bảo "hết luồng chính".
- Mỗi format: bản chất file + lib + chỗ hỏng + dạy API rồi mới code.

### 2026-08-11 — Chốt L2 Product Track trước L3

- User chấp nhận lộ trình: ingest → ETL → metadata → chunking → session memory → polish → BUILD → rồi mới L3. *(V2 thay bằng Phase A/B/C/D.)*

### 2026-08-10 — Pass 💻 S16 Ragas evaluation

- Pha 1 collect (pipeline thật → `clinic_RAG.jsonl`) + Pha 2 Ragas 4 metrics. Mock interview 4+/5.

### 2026-08-09 — Pass 💻 S15 Golden dataset

- Pipeline pre/post filter + LLM usable + dedup. Mock interview 5 câu: **4+/5 accept**.

### 2026-08-08 — Thêm Mock Interview Rule + Session CRITICAL marking

- **User request:** đóng vai mentor enterprise thực chiến; note session nào cần chú tâm học kỹ nhất. *(Nội dung rule nay nằm trong teaching protocol V2.)*

---

## Ghi chú kỹ thuật — đọc lại sau

### Citation hard-rule (S12) ≠ Faithfulness (Eval)

| | Hard-rule citation | Faithfulness / groundedness |
|---|---|---|
| **Hỏi gì** | Id trong `citations` có nằm trong list chunk **lần retrieve này** không? | Câu `answer` có thật sự được hỗ trợ bởi chunk đã cite / context không? |
| **Phạm vi S12** | Làm bước lọc này | Đo bằng Ragas (S16) — và từ V2 là mini-eval mỗi session PROVE |

---

## Quy tắc cập nhật (V2)

- Thêm log khi: user pass/fail một GATE, tự phát hiện điểm mù, mẫu khó khăn lặp lại, hoặc cách can thiệp có/không hiệu quả. Log ≤3 dòng/entry (trừ thay đổi cấu trúc lớn).
- Cập nhật mức D1–D7 theo bằng chứng; **không xóa lịch sử**.
- Tiến độ session: CHỈ sửa bảng tiến độ trong `ROADMAP_V2.md`. File này không chứa % hay checklist.

### 2026-10-05 — WHY-TO-PRODUCTION-FIRST

- User bị mông lung khi fixture-specific code (A3 multi-page table) không tự generalize sang production; cần luôn phân biệt **learning mechanism** với **production solution**.
- Teaching protocol mới bắt buộc: WHY LEARN → PRODUCTION REALITY/READINESS → MINIMUM CODE → MUST UNDERSTAND → NOT BUILD/BUILD LATER → PRODUCTION ANSWER.
- Với ingestion/automation, luôn trả lời “máy tự biết bằng signal/gate nào?”; ưu tiên parser/library + quality gate + cascade/escalation, chỉ custom heuristic khi eval chứng minh cần.
