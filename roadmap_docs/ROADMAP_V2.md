# RAG Clinic — Roadmap V2 (ĐANG HIỆU LỰC)

> **Trạng thái:** kích hoạt 2026-08-16 (user duyệt). File này thay `LEARNING_PATH.md` làm
> **nguồn sự thật duy nhất** về lộ trình + tiến độ + Pareto 80% + electives.
> Teaching rules đi kèm: `.cursor/rules/rag-clinic-teaching-v2.5.1-reviewed.mdc`. Bản đồ hệ: `roadmap_docs/SYSTEM_MAP.md` (không thay bảng tiến độ dưới).
> `LEARNING_PROFILE.md` chỉ còn giữ điểm khó D1–D7 + log quan sát.
> UI mirror (không phải nguồn sự thật): `frontend/learning-overview.html` — phải khớp file này.

---

## Nguyên tắc thiết kế V2 (khác gì V1)

| # | Nguyên tắc | V1 sai ở đâu |
|---|---|---|
| 1 | **Cascade-first** — dựng xương sống dispatcher 4 tầng NGAY buổi đầu, mỗi session sau lấp 1 tầng | V1 dạy tool rời rạc 7 buổi, tới PDF.8 mới lộ kiến trúc |
| 2 | **Tổ chức theo LỚP BÀI TOÁN**, format chỉ là instance | V1 theo format → trích bảng dạy 5 lần, long-doc dạy 5 lần |
| 3 | **Metric-gated** — session chạm ingest/chunk/retrieval phải show before/after trên mini-eval (golden dataset đã có từ S16) | V1 pass bằng mock interview thuần, không đo số |
| 4 | **Spiral, một hệ thống sống** — mỗi session cắm code mới vào pipeline đang chạy; checkpoint tích hợp mỗi cuối giai đoạn | V1 xếp hàng 42 buổi rồi mới BUILD một lần |
| 5 | **Elective có trigger** — kỹ thuật ít phổ biến chỉ học khi hệ thống thật lộ nhu cầu | V1 nhét RAPTOR/GraphRAG/DSPy/multi-agent làm session bắt buộc |

### Xương sống cascade (dạy ở A0, dùng suốt đời dự án)

```
Đơn vị nhỏ nhất còn nghĩa (trang PDF / section DOCX / URL / sheet)
  │
  ▼
Tier 0  HEURISTIC GATEKEEPER   probe: text layer? scan? form? JS? encoding?   (~0đ, <10ms)
  │ fail/route
  ▼
Tier 1  FAST ALGORITHMIC       PyMuPDF / pymupdf4llm / python-docx / pandas
  │ quality gate fail          / pd.read_html  (bảng: to_pandas / DataFrame)  (FREE, ms)
  ▼
Tier 2  LOCAL DEEP LEARNING    Docling / RapidOCR·Tesseract / PaddleOCR       (FREE, GPU/CPU, giây)
  │ quality gate fail
  ▼
Tier 3  PAID API FALLBACK      LlamaParse / Azure DI / GPT-4o Vision          (TRẢ PHÍ, chỉ đơn vị fail)
```

**Mọi session Phase A trả lời cùng 1 câu hỏi:** "Đơn vị này rơi vào tier nào, gate nào quyết định, fail thì escalate đi đâu, tốn bao nhiêu?"

---

## Trạng thái hiện tại

| Mục | Giá trị |
|---|---|
| **Đã pass (giữ nguyên credit)** | S0–S16, A0–A9 (chi tiết bảng tiến độ cuối file) |
| **Session tiếp theo** | Checkpoint **Auto Fill v0** (không credit session) → **A10** |
| **Còn lại (core)** | 19 sessions: A10–A11 (2) + B (3) + C (8) + D (6) + electives |
| **Deadline thật** | Việc làm trong **12 tuần** (runway ~3–4 tháng). Nhịp: **4 ngày session + 1 ngày build + 2 ngày nghỉ** |
| **Nhịp học + chống burnout** | `.cursor/rules/study-pacing.mdc` · sổ giờ `roadmap_docs/STUDY_LEDGER.txt` |

> Lịch sử: A1/A2 pass trước A0; A0 đã pass (học lại 2026-08-17). A4–A7 pass 2026-10.
> **Thứ tự Phase A còn lại (chốt 2026-10-12):** A8 → A9 → Auto Fill v0 → A10 → A11.
> **Không cắt session nào** — chỉ xếp lại thứ tự theo "session này mở được dự án nào".
> Brief checkpoint: `sessions/AUTO_FILL_V0/brief.md` (không ghi dòng pass session). Mục lục: `sessions/INDEX.md`.

---

## Kiểm tra năng lực xuyên session — Assessment Pilot V1 (2026-10-16)

> Chi tiết: [ASSESSMENT_PROTOCOL_V1.md](ASSESSMENT_PROTOCOL_V1.md) · Evidence: [ASSESSMENT_LOG.md](ASSESSMENT_LOG.md). User yêu cầu cải tiến kỹ năng nhớ lâu / tự giải quyết vấn đề / giao tiếp. **Đây không phải phase/session mới**, không đổi PASS cũ, không tăng deadline hay khóa tiến độ.

- **Session GATE** giữ nguyên: concept + implementation + test đúng scope; không suy ra production-ready.
- **Delayed recall**: chọn mục trọng tâm D+1/D+3/D+7/D+14, 10–15 phút trong **ngày học**, tự nhớ trước khi xem notes; không ép mọi kiến thức qua 4 mốc.
- **Blind problem-solving**: 1 lần/tuần 30–45 phút, luân phiên Python/debug và quyết định Applied AI/engineering ở case mới; thay một slot build/review, **không cộng tải**.
- **Technical interview**: 1 lần/2 tuần 20–30 phút, thay slot apply/review; phỏng vấn thật được tính thay. Chấm cách nói rõ pain/constraint/simplest solution/trade-off/eval/fallback.
- **Điểm 0–3 có bằng chứng** trên 4 trục Python/debug, Applied AI/RAG, engineering judgment, technical communication; không quan sát = `N/O`, không tự chấm. AI trợ giúp phải ghi rõ; không lấy điểm này thay trạng thái `SYSTEM_MAP.md`.
- **Pacing vẫn ưu tiên:** LIGHT recall được làm bình thường; blind/thi interview là HEAVY và chịu giới hạn nghỉ/streak, dời nếu bận hoặc mệt; không thi bù gấp đôi. Chạy thử 2 tuần trước khi quyết định giữ/giảm tải.
- **Ứng tuyển không bị khóa** bởi bài thi hoặc việc chưa hoàn thành ba dự án; dùng điểm yếu từ test để đổi ưu tiên học, không dùng để trì hoãn CV.

---

## LỊCH 6 CYCLE — 3 dự án (user duyệt 2026-09-30)

> 60 ngày làm việc / 12 tuần = **38 ngày session + 18 ngày build + 4 ngày đệm**. Đủ cả 25 session.
> Mỗi cycle 2 tuần và **kết thúc bằng artifact demo được** — không học suông.

### Ba dự án và session nào phục vụ mấy dự án

| Session | Clinic | Auto Fill hóa đơn | HR autoflow |
|---|:-:|:-:|:-:|
| **A4** bảng mọi format · **A7** OCR · **A9** gate+metadata · **A6** clean · **A8** PII | ✓ | ✓ | ✓ |
| **A5** data vs knowledge · **A10** cost ledger | ✓ | ✓ | |
| A11, B1, B2, B3, C6, C7 | ✓ | | |
| C1, C2, C3, C4, C8 | ✓ | một phần | |
| C5 Postgres | | ✓ | ✓ |
| D1, D3, D5, D6 | ✓ | D5 (duyệt) | ✓ |

**Cụm A4 + A7 + A8 + A9 phục vụ cả 3 dự án** → học trước. **Auto Fill gần như không phải RAG**
(structured extraction), nên nó nằm trọn trong Phase A, không cần B1/B2/B3/C6/C7.

#### Checkpoint Auto Fill v0 — learning objectives (không phải session mới)

> Build chen **sau A8 + A9**. Brief: `sessions/AUTO_FILL_V0/brief.md`. **Không** biến A9 thành bài kế toán.

| Mục | Concept (hiểu) | Code (BUILD) | Test chứng minh |
|---|---|---|---|
| Schema dòng hàng | OCR/text → field có kiểu (qty, unit_price, line_total, tax, total) | `pydantic` / dict schema tối thiểu | Parse 1 fixture hóa đơn ra đúng field bắt buộc |
| Extraction success ≠ data correct | Có chữ / có field ≠ số đã đúng nghiệp vụ | — (chốt trong A9 overview) | Giải thích được 2 tín hiệu tách |
| Cross-field validation | `qty × unit_price` (± làm tròn) khớp line; cộng dòng ± thuế/giảm ≈ total | Hàm `validate_invoice(fields) → ok / violations` | Case đúng; case `2×800k` vs total `1.000.000` → fail; không tự chọn field “đúng” |
| Khi mâu thuẫn | Không đoán field sai → flag / human review | `status=needs_review` (hoặc tương đương) | Fail mode: hai số lệch mà vẫn không `ok=True` |
| Field-level eval (lab) | CER (OCR ký tự) ≠ accuracy từng field nghiệp vụ | So sánh field vs gold nhỏ | Bảng: field nào đúng/sai trên 1–N mẫu |
| PII trên phiếu | A8 gate trước khi đưa text vào bot index | Tái dùng A8 | Phiếu có SĐT synthetic không embed bot |

### Sáu cycle

| Cycle | Tuần | Session | Build → Checkpoint |
|---|---|---|---|
| **1** Ingest mọi định dạng | 1–2 | A4–A9 (đã) · *build* Auto Fill v0 · **A10** (1) | dispatcher đa format · PII + quality · **Auto Fill v0** cross-field · long docs |
| **2** Có số, có giá | 3–4 | A10⭐ (2) · *build chen giữa* · A11⭐ (2) · B1 (2) | cost ledger corpus dài + batch hóa đơn · **CV + README + demo video** → **apply từ cuối tuần 4** |
| **3** Thành service | 5–6 | B2 (2) · B3 (1) · query rewriting (1) · C1 (1) · C2 (1) · C3 (1) | eval CI chặn thật 1 commit làm tụt số · `docker compose up` → **demo link** |
| **4** Sprint 2 dự án còn lại | 7–8 | C5 (1) · C4 (1) | Auto Fill full (API + Postgres + batch) 3 ngày · n8n + Gmail/Calendar/Meet 5 ngày → **Portfolio #2 + #3** |
| **5** Cứng hóa production | 9–10 | C7⭐ (2) · *build* · C8⭐ (2) · *đệm* · D1⭐ (2) | PII redact + JWT ACL chạy thật · dashboard Langfuse cost/latency |
| **6** Agentic + giảm xóc | 11–12 | D3 (1) · D5⭐ (2) · D2 (1) · D4 (1) · D6 (1) · C6 (2) | HR bản LangGraph + human-in-the-loop |

Khoá thứ tự vẫn giữ: **B sau A11, C sau B3, D sau C8**. Ba session ⭐ của cycle 5 được ngăn cách,
không dính nhau (luật 2 của `study-pacing`).

**Cycle 6 là giảm xóc** — phỏng vấn ăn thời gian thì hoãn, vì tới tuần 8 đã đủ 3 portfolio.

### Ba lỗ hổng JD (đối chiếu tin tuyển TPHCM 2026)

Soi JD thật (Conarum Entry Level TPHCM, NexGen Bros 1 năm KN 15–25tr, Navigos Junior GenAI):

| Lỗ hổng | Xử lý |
|---|---|
| **n8n / workflow automation** — JD fresher VN hỏi nhiều, roadmap không có | Gấp vào dự án 3, cycle 4 |
| **Cloud / S3 / deploy** — roadmap dừng ở Docker local | Gấp vào lúc deploy, cycle 3 |
| **Query rewriting** — roadmap xếp elective khoá sau B2, nhưng JD gọi tên trực tiếp | 1 ngày trong cycle 3, sau B2 |

Hai điểm mạnh hơn mặt bằng fresher, phải làm nổi bật khi phỏng vấn:
**A10 cost ledger** (JD Navigos: *"trade-offs between quality, latency, and cost efficiency"*) và
**A11+B3 eval có số** (*"offline and online evaluation metrics"*).

---

## Pareto 80% — ưu tiên đi làm (NGUỒN DUY NHẤT)

> Mindmap Level II = catalog. Dưới đây = xương sống cần chú trọng để apply clinic/RAG job.
> Session **không** liệt kê = hữu ích nhưng học sau Pareto (hoặc elective có trigger).

| # | Khối Pareto | Session | Việc làm thật |
|---|---|---|---|
| 1 | Cascade + cost routing | A0, A1, A2, A7, A10 | Sai loài = sai giá / OCR oan / trả phí oan |
| 2 | Bảng → DataFrame | A3, A4, A5 | Fact số clinic; embed vs lookup |
| 3 | Clean + quality + PII | A6, A8, A9, C7 | Rác/PII vào index = hỏng retrieve + rủi ro |
| 4 | Hybrid retrieve + rerank | S0–S16, B2 | Não trả lời đúng nguồn (đã có nền V1) |
| 5 | Eval loop | A11, B3 | Không đo = không biết thay đổi có giúp |
| 6 | Chunk có đo | B1 | Chọn biến thể theo Ragas, không theo cảm giác |
| 7 | Serve tối thiểu | C1, C4 | API + re-ingest/versioning |

**Không thuộc Pareto 80% (vẫn trong core, học đúng thứ tự khóa):** C2, C3, C5, C6, C8, D1–D6.
**Cấm lệch stack:** bảng PDF = PyMuPDF `find_tables` + Docling `export_to_dataframe` — **không** camelot/tabula.

---

## PHASE A — INGESTION CORE (12 slots; A0–A3 đã pass → còn A4–A11)

> Thay thế toàn bộ: L2P-1 (28 buổi) + L2P-2 ETL (3) + L2P-3 META (2) = 33 buổi cũ.

| # | Session | Lớp bài toán | Gộp từ V1 | Deliverable |
|---|---|---|---|---|
| **A0** | 💻 Cascade Skeleton | Kiến trúc waterfall 4 tier + quality-gate interface | PDF.8 (phần kiến trúc), INT.2 (khung) | `dispatcher.py` 4 tier (Tier 2/3 stub), probe+layout cũ cắm vào Tier 0/2 |
| **A1** | ✓ Probe & Gatekeeper | Nhận diện loài tài liệu (mọi format: text-layer, scan, form, static/JS HTML, encoding) | PDF.1 ✓ (2026-08-14) + HTML.3 + phần XLSX.3 | Đã có `probe` |
| **A2** | ✓ Reading Order & Layout | Thứ tự đọc, multi-column, cửa escalate lên DL | PDF.2 ✓ (2026-08-15) | Đã có Docling route |
| **A3** | 💻 Tables I — PDF algorithmic | Khôi phục cấu trúc 2D: lattice (viền) vs stream (khoảng trắng), multi-page stitch | PDF.3 + PDF.4 | Table extractor cắm vào Tier 1/2, đo TEDS trên 3 fixture bảng |
| **A4** | ✓ Tables II — mọi format | Cùng lớp bài toán trên HTML/DOCX/XLSX: `<table>` colspan, paragraph-vs-table order, merged cells, formula-vs-value | HTML.2 + DOCX.1 + XLSX.1 | Bảng từ 3 format ra cùng 1 schema Markdown/records · pass 2026-10-06 |
| **A5** | ✓ Data vs Knowledge | Khi nào embed row, khi nào giữ structured để query; CSV/BOM/delimiter | XLSX.2 + XLSX.3 | lookup vs embed · GATE 5/5 · pass 2026-10-07 |
| **A6** | ✓ Noise & Cleaning | Footer lặp (frequency filter), watermark, boilerplate DOM, heading gãy, markdownify | PDF.5 + ETL.1–3 + HTML.1 + HTML.4 + TXT.2 + DOCX.2 | `cleaner.py` · GATE 5/5 · pass 2026-10-08; footer động = Build Later |
| **A7** | ✓ OCR & Unicode | OCR local + NFC; CER lab tách khỏi `dispatcher.ok` | PDF.6 + TXT.1 + DOCX.3 (ảnh nhúng) | `ocr.py` + nhánh scan · GATE 4/5 · pass 2026-10-12 |
| **A8** | ✓ PII Gate | Trang/section chứa PII → không vào index bot; policy routing | PDF.7 | `pii.py` + gate trước wr_md · GATE 3/3 · pass 2026-10-13 |
| **A9** | ✓ Quality Gate + Metadata | Empty/min-length/garbled check; schema metadata gắn tại dispatch | INT.1 + META.1 + META.2 | `quality.py` + gate sau PII · GATE 3/3 · pass 2026-10-15 |
| **A10** | 💻 Long Docs & Cost Ledger ⭐⭐⭐ | Per-unit routing trên tài liệu dài THẬT (80 trang PDF, 60 trang DOCX, 20 sheet, 40 URL); cost ledger từng tier | PDF.9 + HTML.5 + DOCX.5 + XLSX.4 + TXT.3 + INT.2 | Dispatcher xử lý corpus dài hỗn hợp, in báo cáo: đơn vị nào tier nào, tổng chi phí |
| **A11** | 🎯 **RE-EVAL GATE** | Re-ingest toàn corpus → re-run golden dataset + Ragas → so với baseline S16 | (V1 không có — lỗ hổng lớn nhất) | Bảng số: faithfulness/context_precision trước vs sau L2P. **Gate sang Phase B** |

**Pass Phase A:** tự vẽ cascade theo đơn vị + giải thích cost ledger + số eval cải thiện có bằng chứng.

---

## PHASE B — CHUNKING & RETRIEVAL, METRIC-DRIVEN (3 sessions)

> Thay thế: L2P-4 CHUNK (4 buổi — lý thuyết đã học ở S6/S8, giờ chỉ THÍ NGHIỆM có đo).

| # | Session | Nội dung | Gộp từ V1 |
|---|---|---|---|
| **B1** | 💻 Chunking A/B | Parent-child + contextual + semantic chạy trên corpus MỚI (sau A11); mỗi biến thể đo bằng Ragas, chọn theo số | CHUNK.1–4 |
| **B2** | 💻 Retrieval Regression | Re-tune hybrid (BM25+vector+RRF) + rerank trên corpus mới; xác nhận không tụt so với A11 | (consolidation S9–S12) |
| **B3** | 💻 Eval Harness = CI Gate | Script: mọi thay đổi ingest/chunk → auto chạy eval → fail nếu tụt ngưỡng | mở rộng S16 |

---

## PHASE C — SERVE & SECURE (8 sessions)

> Thay thế: L2P-5 MEM + L2P-6 SHIP + L3 S17–S28 (14 buổi cũ → 8). RAPTOR/GraphRAG → elective.

| # | Session | Nội dung | Gộp từ V1 |
|---|---|---|---|
| **C1** | 💻 FastAPI service | CLI → REST `/query` `/ingest`; async cơ bản | phần S18 api |
| **C2** | 💻 Docker + Chroma server | compose (api/chroma/redis/postgres), migrate store | S17 (docker) + S18 + S19 |
| **C3** | 💻 Session Memory | State ≠ semantic cache; window + context injection | MEM.1 + MEM.2 |
| **C4** | 💻 Re-ingest & Versioning | Doc update → incremental sync, không re-embed cả kho | SHIP.1 + SHIP.2 |
| **C5** | 💻 Postgres HIS/CRM + seed | Schema bệnh nhân/lịch hẹn/thẻ | S20 (phần schema) + S21 |
| **C6** | 💻 Router + Text-to-SQL | Semantic router (vector vs sql); schema injection, validation loop | S24 + S25 + S26 |
| **C7** | 💻 PII Presidio + JWT ACL ⭐⭐⭐ | Redact trước embed; filter 2 vòng metadata + JWT | S20 (auth) + S22 + S23 |
| **C8** | 💻 Resilience + Tracing ⭐⭐⭐ | Circuit breaker, degradation ladder, Langfuse cost/latency | S28 + langfuse |

---

## PHASE D — AGENTIC MINIMUM (6 sessions)

> Thay thế: L4 S29–S40 (13 buổi cũ → 6 core). Multi-agent/DSPy/ColPali → elective.

| # | Session | Nội dung | Gộp từ V1 |
|---|---|---|---|
| **D1** | 📚💻 LangGraph cơ bản ⭐⭐⭐ | StateGraph, node, edge, checkpoint; Planner→Searcher→Writer | S29 + S30 |
| **D2** | 💻 Adaptive Routing | "Câu này có cần retrieval không?" — bypass tiết kiệm token | S31 |
| **D3** | 💻 Tool Calling + Booking | Function calling; agent đặt lịch gọi HIS API | S32 + S35 |
| **D4** | 💻 Critic / Self-check | Is_Supported loop, max vòng lặp, không đoán mò | S33 |
| **D5** | 💻 Human-in-the-loop ⭐⭐⭐ | interrupt → bác sĩ approve → resume checkpoint | S36 |
| **D6** | 💻 Guardrail + Session Eval | SLM check song song stream; đánh giá session-level | S37 + S40 |

---

## SPEC CHI TIẾT SESSION (scope thực thi; không dùng để bó hẹp cách giải thích)

> Nguyên tắc THỰC-TẾ-FIRST + DỄ-HIỂU-FIRST: dạy lib chuẩn doanh nghiệp dùng, user viết phần quyết định (routing/gate/glue), AI cung cấp lib-call. Spec dưới đây giới hạn **tool/deliverable/tiêu chí pass**, không giới hạn explanatory scaffolding. Khi user mơ hồ, AI được phép giải thích dài hơn bằng mental model → input/output → trace fixture → failure mode → API.

> **WHY-TO-PRODUCTION-FIRST (2026-10-05):** mọi concept/case phải được dạy theo `WHY LEARN → PRODUCTION REALITY/READINESS → MINIMUM CODE TO UNDERSTAND → WHAT MUST BE UNDERSTOOD → WHAT NOT TO BUILD/BUILD LATER → PRODUCTION ANSWER`. Code chỉ phục vụ fixture phải ghi rõ **LEARNING DEMO — NOT PRODUCTION SOLUTION**. Với ingestion/automation, bắt buộc giải thích máy tự phát hiện bằng signal/gate nào và fallback/escalation ra sao; không custom-build heuristic nếu eval chưa chứng minh cần.

> **Universal Data Flow (bắt buộc cho mọi session Table/Ingestion, siết A3 & A4):**
> `Raw File → Tool Object → pandas.DataFrame → Markdown / Records`
> Mọi parser trích bảng **bắt buộc** chuẩn hóa về `pd.DataFrame` — **trạm trung chuyển duy nhất** — rồi mới xuất đúng 2 dạng:
> - `df.to_markdown(index=False)` — context cho LLM
> - `df.to_dict(orient="records")` — structured records cho downstream; **A5 mới quyết định embed hay structured lookup**
> Cấm xuất thẳng từ `list` / `str` / grid thô. User **chỉ** viết `if/else`, check ô vàng, map schema cột (`df.rename` / `df.assign`); **cấm** giao bài xử lý chuỗi/mảng cấp thấp.

### A0 — Cascade Skeleton
- **Vấn đề:** clinic nhận hỗn hợp PDF (digital / scan / form / brochure / file hỏng). Không dispatcher thì hoặc mọi file đi Docling (chậm), hoặc lỡ gửi cả file vào API trả phí.
- **Lib chuẩn:** T0 `pymupdf` (`page.widgets()`, `get_text()`, `get_images()`, `find_tables()`); T1 `pymupdf4llm.to_markdown`; T2 Docling `DocumentConverter.convert` + `export_to_markdown`; gate tái dùng `gate_markdown`; T3 stub — không import LlamaParse.
- **User viết:** waterfall `dispatch_pdf` — T0→T1→T2→T3, early-return khi skip/pass. Cắm probe (A1) vào T0, Docling layout (A2) vào T2. Output = `DispatchResult` (dataclass), không f-string.
- **Giới hạn:** chỉ page 0; OCR T2 = stub; T3 = stub cấm gọi API; không HTML/DOCX/XLSX; không OCR thật (A7); không PII (A8); không per-page dài (A10); không nối `build_store`.
- **Fixture:** `clinic_digital_simple.pdf`, `clinic_form_fillable.pdf`, `clinic_scan_mo.pdf`, `clinic_brochure_laser.pdf`, `clinic_bang_gia_co_vien.pdf`, `corrupted_clinic.pdf`, `clinic_cam_nang_2cot.pdf`.

### A3 — Tables I (✓ đã pass; giữ spec để review + trả nợ cắm dispatcher)
- **Vấn đề:** bảng giá PDF bẻ sai cột / mất trang 2 → bot trả sai giá.
- **Universal Data Flow:** `PDF → tab (Tool Object) → pd.DataFrame → df.to_markdown(index=False)` + `df.to_dict(orient="records")`. Không xuất thẳng từ list/str.
- **Lib chuẩn:** `page.find_tables(strategy="lines")` → `tab.to_pandas()`; nhiều trang → `pd.DataFrame(raw, columns=cột_trang_1)` + `pd.concat`; không kẻ → Docling `export_to_dataframe`; xuất `df.to_markdown(index=False)` + `df.to_dict(orient="records")`.
- **User viết:** nhánh quyết định (lines có bảng → pymupdf / rỗng → Docling); check ô vàng (Laser `4.500.000`, HIFU Body `15.000.000`); map tên cột (`df.rename`, `df.assign`). **Chỉ** `if/else` + ô vàng + schema. **Cấm** xử lý chuỗi/mảng/con trỏ cấp thấp.
- **Giới hạn:** không camelot/tabula; không TEDS full (chỉ ô vàng); không tự viết markdown table; không HTML/DOCX/XLSX (A4); không embed-vs-lookup (A5).
- **Fixture:** `clinic_bang_gia_co_vien/khong_vien/2_trang.pdf`.

### A4 — Tables II mọi format (✓ 2026-10-06)
- **Vấn đề:** cùng bảng giá nhưng ở HTML (colspan), DOCX (bảng xen paragraph), XLSX (merged cells, formula).
- **Universal Data Flow:** `HTML/DOCX/XLSX → Tool Object → pd.DataFrame (cùng schema) → df.to_markdown(index=False)` + `df.to_dict(orient="records")`.
- **Lib chuẩn:** HTML → `pd.read_html` (tự xử colspan/rowspan); DOCX → `python-docx` (`doc.tables`, thứ tự qua `doc.iter_inner_content()`); XLSX → `pd.read_excel` + `openpyxl` (`data_only=True` cho value, `ws.merged_cells` cho merged).
- **User viết:** `if/else` chọn parser theo đuôi file; map 3 nguồn về cùng schema bằng `df.rename(columns=...)` / `df.assign(...)`; check ô vàng. **Chỉ** điều kiện + schema + ô vàng. **Cấm** duyệt cell/chuỗi cấp thấp (colspan, merged range… để lib lo).
- **Giới hạn:** không parse OOXML/XML tay; không headless browser; không quyết embed (A5).
- **Fixture:** `clinic_bang_gia_web.html`, `clinic_phac_do_co_bang.docx`, `clinic_bang_gia_merged_cell.xlsx`.
- **Invariant production:** `header=k` = hàng tên cột trên *file đó* (fixture A4 dùng `k=1` vì hàng 0 là title — LEARNING DEMO, không phải luật mọi Excel).

### A5 — Data vs Knowledge
- **Vấn đề:** bảng giá = fact chính xác; embed văn xuôi dễ trả sai số. Khi nào embed records, khi nào giữ structured?
- **Lib chuẩn:** `pd.read_csv(..., encoding="utf-8-sig", sep=None, engine="python")` (BOM + delimiter); pandas lookup/filter làm nguồn trả lời số.
- **User viết:** quyết định per-nguồn: câu ngữ nghĩa → embed records; câu số chính xác → structured lookup.
- **Giới hạn:** chưa text-to-SQL, chưa router (C6).
- **Fixture:** `clinic_bang_gia_dich_vu.xlsx`, `clinic_pms_export_gia.csv` (giá cố ý lệch PDF).

### A6 — Noise & Cleaning
- **Vấn đề:** footer lặp/watermark/nav rác/heading gãy lọt vào chunk → retrieval nhiễu.
- **Lib chuẩn:** footer lặp → frequency filter (`collections.Counter` dòng qua trang, bỏ dòng lặp ≥N); HTML → BeautifulSoup `decompose()` + `markdownify`; unicode/mojibake → `ftfy.fix_text` / `unicodedata.normalize`; heading gãy → regex 1 dòng.
- **User viết:** `cleaner.py` nối sau parser + before/after trace.
- **Giới hạn:** mỗi loại noise đúng 1 kỹ thuật; không ETL framework.
- **Fixture:** `clinic_sop_footer_lap.pdf`, `clinic_watermark_vector.pdf`, `clinic_chinh_sach_dat_huy.html`, `clinic_doc_heading_gay.md`.

### A7 — OCR & Unicode (✓ 2026-10-12 — đồng bộ brief)
- **Vấn đề:** scan mờ + tiếng Việt NFD/NFC → OCR sai số / so khớp lệch mã.
- **Lib chuẩn:** Docling OCR (RapidOCR sẵn) hoặc `pytesseract.image_to_string(img, lang="vie")`; `unicodedata.normalize("NFC", s)`; CER lab → `jiwer.cer(ref, hyp)` **chỉ khi có ground truth**.
- **User viết:** thay `ocr-stub` bằng OCR + NFC. `dispatcher.ok` = OCR trả chữ không rỗng — **không** set `ok` bằng CER; **không** coi `ok` = ingest-ready.
- **Giới hạn:** không train model; không thêm engine nếu stack hiện có đủ; không heuristic chất lượng ingest (A9); không cross-field hóa đơn (Auto Fill v0).
- **Fixture:** `clinic_scan_mo.pdf` (+ gold text nhỏ), `clinic_font_loi_tieng_viet.pdf`, `ocr_rac_clinic.txt`.

### A8 — PII Gate (✓ 2026-10-13)
- **Vấn đề:** phiếu khách chứa SĐT/CCCD — cấm vào index bot.
- **Lib chuẩn:** Presidio `AnalyzerEngine.analyze` (+ recognizer VN sau nếu cần).
- **User viết:** gate trong dispatcher: có PII → skip embed (policy routing). Policy demo: không `PERSON` (false positive tiếng Việt).
- **Giới hạn:** chỉ chặn; redact đầy đủ + ACL = C7. Không tự viết bộ regex lớn. Không cross-field tiền (Auto Fill). Chưa production-ready.
- **Fixture:** `clinic_phieu_khach_co_pii.pdf` · đối chứng text sạch (SOP có hotline có thể bị coi là phone).

### A9 — Quality Gate + Metadata (✓ 2026-10-15)
- **Vấn đề:** Document rác (rỗng/garbled) lọt embed; chunk không truy được nguồn; nhầm “có text/`ok`” với “đủ chất lượng / đúng dữ liệu”.
- **Lib chuẩn:** `pydantic.BaseModel` schema 7 field; gate empty/min-length; garble demo = tỷ lệ `�` (không đếm dấu câu markdown như rác).
- **User viết:** ngưỡng gate + gắn metadata tại dispatch (sau PII).
- **Concept:** tách (1) OCR success, (2) text quality (A9), (3) cross-field (Auto Fill v0).
- **Giới hạn:** chưa versioning (C4); chưa `qty×price`; chưa production-ready.

### A10 — Long Docs & Cost Ledger ⭐⭐⭐
- **Vấn đề:** tài liệu thật dài (80 trang PDF, 20 sheet, 40 URL) — route per-unit, trả phí chỉ đơn vị fail.
- **Lib chuẩn:** dispatcher sẵn có chạy per-page; cost ledger = list dict → `pd.DataFrame(...).groupby("tier")`.
- **User viết:** vòng per-unit + báo cáo đơn vị nào tier nào, tổng chi phí.
- **Bảng nhiều trang (case 2 — user yêu cầu 2026-08-17, bắt buộc khi tới A10):** mặc định mỗi `Table` = một `DataFrame` (không concat mù). Chỉ dán khi cùng section/caption; hai bảng **cùng cột nhưng khác nghĩa** (heading đổi) → tách. Fixture: PDF dài có (1) một bảng kéo trang, (2) bảng thứ hai cùng schema sau caption mới. Ô vàng: không được trộn hai bảng thành một.
- **Giới hạn:** fixture dài tạo bằng script khi tới session; không async/parallel.

### A11 — RE-EVAL GATE 🎯
- Chạy lại golden dataset (S15) + Ragas 4 metrics (code S16 sẵn) trên corpus re-ingest; so bảng số với baseline. Không dạy metric mới. **Gate sang Phase B.**

### B1 — Chunking A/B
- LangChain `ParentDocumentRetriever` (parent-child), contextual prefix (gắn header vào chunk), `SemanticChunker`. Mỗi biến thể đo Ragas → chọn theo số. Không RAPTOR.

### B2 — Retrieval Regression
- Re-tune hybrid BM25+vector+RRF + rerank (code S9–S12 sẵn) trên corpus mới; xác nhận không tụt so A11.

### B3 — Eval Harness = CI Gate
- `pytest` + script: mọi thay đổi ingest/chunk chạy eval tự động, fail nếu tụt ngưỡng. 1 lệnh chạy được.

### C1 — FastAPI service
- `FastAPI()` + pydantic models, `/query` `/ingest`, uvicorn. Chưa auth (C7), chưa docker (C2).

### C2 — Docker + Chroma server
- docker compose: api/chroma/redis/postgres; migrate Chroma persist-dir → server mode.

### C3 — Session Memory
- LangChain `RunnableWithMessageHistory` (hoặc LangGraph checkpointer); window + context injection; state ≠ semantic cache (redis đã có S14).

### C4 — Re-ingest & Versioning
- Hash file (`hashlib.sha256`) + id ổn định + upsert Chroma; chỉ re-embed file đổi.

### C5 — Postgres HIS/CRM
- SQLAlchemy models + seed bệnh nhân/lịch hẹn/thẻ.

### C6 — Router + Text-to-SQL
- LangChain `SQLDatabase` + `create_sql_query_chain`; schema injection; validation loop (execute → bắt lỗi → retry ≤2). Router semantic vector-vs-sql.

### C7 — PII Presidio + JWT ACL ⭐⭐⭐
- Presidio `AnonymizerEngine` redact trước embed; JWT qua FastAPI `HTTPBearer` + `pyjwt`; filter metadata 2 vòng.

### C8 — Resilience + Tracing ⭐⭐⭐
- `tenacity` retry, `pybreaker` circuit breaker, degradation ladder (paid→local→cache); Langfuse SDK cost/latency.

### D1 — LangGraph cơ bản ⭐⭐⭐
- `StateGraph`, node/edge, `MemorySaver` checkpointer; Planner→Searcher→Writer.

### D2 — Adaptive Routing
- Node quyết "câu này cần retrieval không" → bypass tiết kiệm token.

### D3 — Tool Calling + Booking
- `llm.bind_tools` + `ToolNode`; agent đặt lịch gọi HIS API (C5).
- **Minimal agent safety (concept + glue):** kiểm tra quyền/role trước khi gọi tool; không coi LLM “nói đã book” = thành công — phải đọc response API; **idempotency** tối thiểu (client request id / không double-book khi retry). Không thêm framework mới.

### D4 — Critic / Self-check
- Is_Supported loop, max 2 vòng, không đoán mò.
- **Concept:** abstention khi retrieval không đủ bằng chứng — nối với citation/faithfulness (A11/S16), không session riêng.

### D5 — Human-in-the-loop ⭐⭐⭐
- LangGraph `interrupt()` → bác sĩ approve → resume từ checkpoint.
- **Scope HITL:** hành động rủi ro (đặt lịch, gửi dữ liệu, ghi DB) — approve trước side-effect; sau resume xác nhận tool đã chạy thật.

### D6 — Guardrail + Session Eval
- SLM check song song stream; đánh giá session-level trên golden hội thoại.
- **Concept tối thiểu:** prompt injection từ document/tool output không tin cậy → không escalate quyền; chi tiết ACL sâu = C7.

---

## ELECTIVES — chỉ học khi trigger xuất hiện

| Elective | Trigger kích hoạt | Từ V1 / ghi chú |
|---|---|---|
| **Query transforms** (rewrite / HyDE / sub-query / fusion) | Sau **B2**: context recall/precision không lên dù ingest đã sạch + hybrid+rerank đã tune | Mindmap L2 — **không** học trước A11/B2 |
| RAPTOR | Câu hỏi "tổng hợp toàn năm" fail trên hybrid+rerank | S17/S27 |
| GraphRAG | Câu hỏi quan hệ thực thể đa bước fail | S24/S27 |
| Multi-hop RAG | Câu 2-hop thật xuất hiện trong log user | S34 |
| Multi-agent (CrewAI) | 1 graph LangGraph không đủ điều phối | S38 |
| DSPy / fine-tune bge-m3 / ColPali | Eval chạm trần dù đã tune ingest+chunk | S39 |
| CRAG web search | Nhu cầu dữ liệu ngoài corpus | S32 |

---

## Tổng kết số lượng

| | V1 còn lại | V2 còn lại |
|---|---|---|
| Ingestion | 26 (L2P-1) + 3 ETL + 2 META = 31 | 10 (A0, A3–A11) |
| Chunking/Memory/Ship | 4 + 2 + 2 = 8 | 3 (B) + 2 (C3, C4) |
| L3 | 12 | 6 (C1–C2, C5–C8) |
| L4 | 12 | 6 (D) |
| **Tổng core** | **63 + BUILD** | **27** (electives riêng) |

## Bảng tiến độ (NGUỒN DUY NHẤT khi V2 kích hoạt)

| Session | Trạng thái | Ngày | Ghi chú |
|---|---|---|---|
| S0–S16 | ✓ | ≤2026-08-10 | Nền V1, giữ credit |
| A1 (PDF.1) | ✓ | 2026-08-14 | mock 4/5 |
| A2 (PDF.2) | ✓ | 2026-08-15 | mock 4/5 |
| A0 | ✓ | 2026-08-17 | học lại; mock 4/5; siết T3 ≠ scan |
| A3 | ✓ | 2026-08-17 | 3/3 ô vàng; mock 4/5; siết A10 = case 2; dispatcher chưa cắm markdown bảng |
| A4 | ✓ | 2026-10-06 | mock 4/5; header=k theo file |
| A5 | ✓ | 2026-10-07 | mock 5/5; lookup vs embed; BOM; sheet ngừng |
| A6 | ✓ | 2026-10-08 | mock 5/5; Counter + HTML + heading; footer động = Build Later |
| A7 | ✓ | 2026-10-12 | mock 4/5; OCR+NFC; CER lab ≠ ok; ok ≠ ingest-ready |
| A8 | ✓ | 2026-10-13 | GATE 3/3; Presidio + skip trước embed; A8≠C7; ok≠pass PII |
| A9 | ✓ | 2026-10-15 | GATE 3/3; quality sau PII + IngestMetadata 7 field; ≠ Auto Fill |
| A10–A11 | ○ | | |
| B1–B3 | ○ | | khóa tới A11 |
| C1–C8 | ○ | | khóa tới B3 |
| D1–D6 | ○ | | khóa tới C8 |
