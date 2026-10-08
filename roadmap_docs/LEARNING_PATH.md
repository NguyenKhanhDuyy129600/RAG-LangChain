# RAG Clinic — Lộ trình học (Python + RAG song song)

> ⚠️ **ĐÃ THAY THẾ (2026-08-16):** Lộ trình + tiến độ hiện tại nằm ở **`ROADMAP_V2.md`**.
> Quy tắc dạy hiện tại: `.cursor/rules/rag-clinic-teaching-v2.5.1-reviewed.mdc`. File này là lịch sử V1, không dùng làm tiến độ.
> File này giữ lại làm LỊCH SỬ V1 — AI **không** dùng để dạy hay cập nhật tiến độ.

> ~~**AI đọc file này TRƯỚC** khi hướng dẫn user. Kết hợp với `CLAUDE.md` (quy tắc dạy) và `RAG_roadmap_spec.md` (spec kỹ thuật).~~

---

## Trạng thái hiện tại

| Mục | Giá trị |
|---|---|
| **Restart** | Có — quay lại **Level 1 từ S0** (2026-06) |
| **Session tiếp theo** | **→ L2P-1.PDF.3** (Table Lattice). **PDF.2 ✓** 2026-08-15 mock 4/5 + Q3 siết |
| **Đã xong** | S0–S16. **L2P:** PDF.1, PDF.2 |
| **Level đang học** | **L2 Product Track** — **~42 sessions** |
| **Code trên disk** | Probe + 4LLM + cửa (`picture text`) + Docling bảng/layout (`parser.py`) |
| **Ghi chú 2026-08-15** | PDF.2: 2 cột → 4LLM; brochure cửa fail → Docling; không XY-Cut tay. Q3: Docling rẻ/local, không phải lúc nào cũng nhanh hơn LlamaParse. |

User mục tiêu: **xử lý được dữ liệu thực tế doanh nghiệp**, không chỉ file lý tưởng.

---

## Triết lý học (siết lại 2026-08-13 — theo yêu cầu user)

> **KHÔNG học vẹt, KHÔNG học cho biết. Học để GIẢI QUYẾT bài toán thực tế doanh nghiệp.**

### 5 nguyên tắc cốt lõi

| # | Nguyên tắc | Giải thích |
|---|---|---|
| 1 | **BÀI TOÁN TRƯỚC, KỸ THUẬT SAU** | Mỗi session bắt đầu: "Doanh nghiệp/clinic đang đau gì? Bài toán thực tế là gì?" Không phải: "Hôm nay học lib X." |
| 2 | **RA QUYẾT ĐỊNH, KHÔNG CHỈ BIẾT API** | User phải biết: **khi nào** dùng free, **khi nào** trả phí, **khi nào** cần OCR. Biết **vì sao** chọn cách này. |
| 3 | **TRADE-OFF RÕ RÀNG** | Mỗi kỹ thuật: cái gì được, cái gì mất. Khi nào dùng, khi nào **KHÔNG** dùng. Free giải được gì? Trả phí thì được thêm gì? |
| 4 | **VẬN DỤNG ĐƯỢC** | Pass khi user **giải quyết được case thực tế**. Code chạy được ≠ pass. Phải giải thích được **vì sao chọn cách này**. |
| 5 | **COST-AWARE** | Doanh nghiệp luôn quan tâm chi phí. Mỗi bước: "Có cách miễn phí không? Trả tiền thì đáng không?" |

### Cách dạy mới (L2P trở đi)

```
1. Bài toán thực tế  — "Clinic có 100 file hỗn hợp, làm sao ingest tiết kiệm nhất?"
2. Decision tree    — File này thuộc loại nào? → Dùng gì? → Vì sao?
3. Free vs Paid     — Cái gì miễn phí giải được? Cái gì bắt buộc trả tiền?
4. Dạy kỹ thuật     — Bản chất + API + chỗ hay hỏng
5. Thực hành        — User tự code trên file clinic thật
6. Failure mode     — Sai thì sao? Debug thế nào? Dấu hiệu nhận biết?
7. Stress test      — Đổi file, thêm edge case, user xử lý được không?
```

### AI phải dạy decision framework

Ví dụ cho Ingest (L2P-1a):

```
                    ┌── Text PDF (copy được) ─────┬── Đơn giản ──→ PyPDF (FREE)
                    │                             └── Bảng/layout ─→ LlamaParse (TRẢ PHÍ)
      File ─────────┤
                    ├── Scan PDF (không copy) ───────────────────→ OCR (Tesseract FREE / Azure TRẢ PHÍ)
                    │
                    ├── Word (DOCX) ─────────────────────────────→ python-docx (FREE)
                    │
                    ├── HTML ────────────────────────────────────→ markdownify (FREE)
                    │
                    └── Excel ───────────────────────────────────→ pandas / openpyxl (FREE)
```

**User phải tự vẽ được decision tree này sau khi học.**

### Cấm AI

- Liệt kê lib rồi bảo user tự suy → **phải dạy decision framework**
- "Luồng chính xong" mà user chưa biết xử lý edge case
- Code chạy = pass → **phải giải thích được VÌ SAO chọn cách này**
- Học API mà không biết khi nào KHÔNG dùng API đó
- Kêu user tự code khi chưa dạy API/lib đó

### Nguyên tắc cũ vẫn giữ

- User tự code (AI không dump file)
- 1 concept / lần
- Pass bằng giải thích + case, không chỉ script chạy
- Mock interview trước khi ✓

---

## Khung MỖI session (pass theo test thực tế, không theo phút)

```
Ctx — (Nếu component mới) AI brief: vấn đề hiện tại → component làm gì → chỗ gắn trên pipeline đã biết
F  — User tự mô tả: mũi tên + Input/Xử lý/Output + trace dữ liệu + điểm chưa chắc
✓F — AI hỏi 1–2 lỗ hổng; pass khi nối được input → biến đổi → output → hàm kế
P  — Python micro: 1 concept chỉ khi F làm lộ chỗ thiếu
T  — Thực hành nhỏ đúng chỗ kẹt
✓  — Test bằng giải thích, trace hoặc chạy practice
R  — RAG session: 📚 lý thuyết HOẶC 💻 code theo roadmap
S  — Stress-test: đổi input/điều kiện rồi dự đoán output hoặc điểm hỏng
```

**Không** yêu cầu F cho API/hệ thống user chưa được Ctx.

**Ký hiệu roadmap:** `📚` = lý thuyết, không code | `💻` = viết code | `P` = Python căn bản

---

## Curriculum Python (chỉ cái RAG cần)

### Giai đoạn A — Nền (Level 1)

| Module | Nội dung | Dùng trong project |
|---|---|---|
| **P1** | Biến, kiểu `str/int/bool/list` | Mọi file |
| **P2** | `def`, `return`, tham số, `-> type` | Mọi hàm |
| **P3** | `if/else`, `for`, `in` | Loop, điều kiện |
| **P4** | `import`, module, `if __name__ == "__main__"` | Chạy từ `src/` |
| **P5** | `dict`, `{**a, **b}` | `metadata` |
| **P6** | `Path`, `with open()`, đọc/ghi file | loader, cache |

### Giai đoạn B — Level 2

| Module | Nội dung | Session RAG |
|---|---|---|
| **P7** | `append` vs `extend`, `[0]`, `len()` | S8 splitter |
| **P8** | Tuple `("#", "H1")` | S8 MarkdownHeader |
| **P9** | API client, `kwargs` | S7 LlamaParse |
| **P10** | `try/except`, đọc traceback | Debug |
| **P11** | Class, `Settings`, object | config.py |
| **P12** | `async` (lý thuyết) | S14 Redis |

### Giai đoạn C — Level 3+

| Module | Nội dung | Session RAG |
|---|---|---|
| **P13** | Pydantic `BaseModel` | S12 |
| **P14** | Docker, env | S18 |
| **P15** | SQL `SELECT` cơ bản | S21 |

Thư mục thực hành: `practice/` (tạo khi bắt đầu P1).

---

## Level 1 — Chi tiết từng session (RESTART)

### Session 1 — `P1` + `📚 S0`

| Block | Nội dung |
|---|---|
| **P1** | Biến, kiểu, `print`, f-string |
| **T** | `practice/practice_p1.py`: 3 biến clinic, in câu |
| **✓** | Phân biệt `str` vs `int`? |
| **R 📚 S0** | Vector, embedding, cosine, Chroma, Ollama — không code |
| **S** | "Giá laser môi" → embedding → search khác SQL LIKE thế nào? |

---

### Session 2 — `P2` + `P4` + `💻 S1`

| Block | Nội dung |
|---|---|
| **P2** | `def`, `return` |
| **P4** | `import`, cấu trúc thư mục `src/` |
| **T** | `practice/practice_p2.py`: hàm `greet(name) -> str` |
| **R 💻 S1** | `.env`, `config.py`, test Ollama embed |
| **S** | `Settings` đọc key từ đâu? |

**Deliverable S1:** `config.py` + 1 script test embed in ra vector length.

---

### Session 3 — `P6` + `💻 S2`

| Block | Nội dung |
|---|---|
| **P6** | `Path`, đọc file text |
| **T** | Đọc 5 dòng đầu file `.md` trong `data/processed/` |
| **R 💻 S2** | `loader.py` — PyPDF → `List[Document]` |
| **S** | `Document.page_content` là kiểu gì? |

---

### Session 4 — `P3` + `P7` + `💻 S3`

| Block | Nội dung |
|---|---|
| **P3** | `for` loop list |
| **P7** | `append`, `len` |
| **T** | List 3 string → append → in từng phần |
| **R 💻 S3** | `text_splitter.py` (RecursiveCharacter) + `store.py` |
| **S** | `chunk_overlap=50` nghĩa là gì? |

---

### Session 5 — `P5` + `P11` + `💻 S4`

| Block | Nội dung |
|---|---|
| **P5** | `dict`, key/value |
| **P11** | Class `Settings` đơn giản |
| **T** | Dict metadata giả: `source`, `page` |
| **R 💻 S4** | `retriever.py` + `main.py` (chat loop) |
| **S** | `retrieve` trả `list` gì? |

---

### Session 6 — Ôn P1–P6 + `💻 S5`

| Block | Nội dung |
|---|---|
| **P** | Đọc top-down toàn pipeline L1 |
| **R 💻 S5** | 10 câu hỏi thật, Known Issues |
| **S** | Câu nào fail vì chunking? Vì retrieval? |

**Hoàn thành L1** → sang Level 2 (`S6`).

---

## Level 2 — Map Python ↔ RAG (tóm tắt)

| Session RAG | Python trước session | Ghi chú |
|---|---|---|
| 📚 S6 | P5 (dict metadata) | Lý thuyết chunk |
| 💻 S7 | P6, P9, P10 | `parser.py`, LlamaParse, cache |
| 💻 S8 | P7, P8, P5 | MarkdownHeaderTextSplitter |
| 📚 S9 | P3, P5 | BM25, RRF — lý thuyết |
| 💻 S10–S11 | P7, P3 | Hybrid, HyDE |
| 💻 S12 | P11, P13 | Pydantic output |
| 📚 S13 | — | FinOps lý thuyết |
| 💻 S14–S16 | P10, P12 | Redis, Ragas |

Chi tiết kỹ thuật L2–L4: `RAG_roadmap_spec.md`.

---

## Level 2 — Product Track (sau S16) — **bắt buộc trước L3**

> **Mục tiêu:** Nắm bản chất từng khối nền đủ để **tự thiết kế + xử lý edge case thực tế**, không chỉ môi trường hoàn hảo.  
> **Siết 2026-08-14:** User yêu cầu **HỌC SÂU, KHÔNG HỌC NHANH**. Mỗi định dạng file = nhiều session, cover đủ case doanh nghiệp.  
> **Không đếm** vào % S0→S40. Checklist **L2P** trong `LEARNING_PROFILE.md`.  
> **Cách học:** bản chất trước → failure mode → edge case → code → đo → stress + mock interview.

### Chuẩn pass L2P (áp dụng mọi session)

**Điều kiện chính (bắt buộc bằng lời + case):**
1. **Bản chất** — khối này giải quyết đau gì? Không có nó thì pipeline hỏng thế nào?
2. **Failure mode** — khi nào tool/kỹ thuật này fail? Dấu hiệu nhận biết?
3. **Edge case** — đã thử với file thực tế chưa? Case nào khó nhất?
4. **Data flow** — Input | Xử lý | Output + trace 1 ví dụ clinic thật.
5. **Trade-off** — khi nào dùng / không dùng; debug thế nào.
6. **Mock interview** — ≥5 câu; pass khi **4/5** mức accept senior.

**Code chạy = bằng chứng phụ, không đủ nếu thiếu (1)–(5).**

**Nhịp dạy:** 1 concept / session. Không gộp nhiều khối vào một buổi.

```
L2 curriculum (S6–S16) ✓
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  L2P-1: DOCUMENT INGESTION TRACK (~28 sessions)            │
│  ├── PDF Track      (9 sessions)  ⭐⭐⭐ + Long doc         │
│  ├── HTML Track     (5 sessions)  + Long / multi-page      │
│  ├── DOCX Track     (5 sessions)  + Long doc               │
│  ├── Spreadsheet    (4 sessions)  + Large workbook         │
│  ├── Plain Text     (3 sessions)  + Long dump              │
│  └── Integration    (2 sessions)                           │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
L2P-2   ETL / data cleaning (3 sessions)
L2P-3   Metadata schema + enrichment (2 sessions)
L2P-4   Advanced chunking (4 sessions)
L2P-5   Short-term session memory (2 sessions)
L2P-6   Polish ship (2 sessions)
        │
        ▼
BUILD   Demo + giải thích E2E architecture + vẽ decision tree
        │
        ▼
S17…    Level 3 (chỉ sau BUILD)
```

---

## L2P-1: Document Ingestion Track ⭐⭐⭐

> **Triết lý:** PDF/HTML/DOCX không phải "gọi API là xong". Mỗi định dạng có **anatomy riêng, failure mode riêng, edge case riêng**. Học sâu từng cái = xử lý được dữ liệu thực tế doanh nghiệp.

### Nguyên tắc xuyên format — tài liệu DÀI + cost (2026-08-14)

> Doanh nghiệp **không** gửi file 3 trang. Cẩm nang 80 trang, phác đồ Word 60 trang, workbook 20 sheet, site chính sách 40 URL — đó mới là mặc định.

**1. Đơn vị route ≠ cả file.** Probe/parse theo đơn vị nhỏ nhất còn ý nghĩa:

| Format | Đơn vị route | Ví dụ clinic |
|---|---|---|
| PDF | **trang** (hoặc vùng trang) | Trang 1–40 text FREE; trang 41–48 bảng; trang 79–80 scan OCR |
| DOCX | **section / heading block** | Chương SOP text; khối bảng liều; ảnh before/after |
| HTML | **URL / block DOM** | Trang tĩnh markdownify; chỉ trang JS mới browser |
| Excel | **sheet / vùng dùng** | Sheet giá embed; sheet trống/ngừng bán bỏ; không LLM cả workbook |
| TXT/MD | **phần / heading** | Không nhét 200 trang OCR dump thành 1 chunk |

**2. Cascade cost (rẻ trước, trả phí khi gate fail):**
`probe đơn vị → parser FREE → quality gate → chỉ đơn vị fail mới escalate (OCR / layout / Vision / LlamaParse)`

**Cấm:** gửi cả file 80 trang vào API trả phí vì “có 2 trang khó”.

**3. Session Long document** = bài **tổng hợp** cuối mỗi format (sau khi đã học từng failure mode trên file ngắn). Fixture dài tạo **khi tới session đó**.

### PDF Track (9 sessions) ⭐⭐⭐ — File phổ biến nhất doanh nghiệp

| Session | Tên | Bài toán thực tế | Phải nắm được | Fixture cần |
|---|---|---|---|---|
| **PDF.1** | Anatomy & Probe | "File này digital hay scan? Form hay text?" | BBox, text layer, `/Font`, page = image-only?, form field | `digital.pdf`, `scan.pdf`, `form_fillable.pdf` |
| **PDF.2** | Layout & Reading Order | "Cẩm nang 2 cột bị đọc sai thứ tự" | XY-Cut concept, khi nào PyPDF fail, multi-column detection | `cam_nang_2cot.pdf`, `brochure_laser.pdf` |
| **PDF.3** | Table Extraction (Lattice) | "Bảng giá có viền bị parse sai cột" | Lattice mode (line detection), camelot/tabula | `bang_gia_co_vien.pdf` |
| **PDF.4** | Table Extraction (Stream) | "Bảng giá KHÔNG viền — khoảng trắng làm cột" | Stream mode (whitespace analysis), multi-page stitch | `bang_gia_khong_vien.pdf`, `bang_gia_2_trang.pdf` |
| **PDF.5** | De-noising | "Footer 'Trang 3/10' lặp mọi chunk" | Frequency filter, watermark removal, scan artifact | `sop_footer_lap.pdf`, `scan_watermark.pdf` |
| **PDF.6** | OCR & Unicode | "Scan mờ + tiếng Việt lỗi font" | Tesseract/PaddleOCR, NFC normalization, CER concept | `scan_mo.pdf`, `font_loi_tieng_viet.pdf` |
| **PDF.7** | PII & Security | "Phiếu khách có SĐT/CCCD" | Clinic rule: scan khách ≠ bot; PII detection concept | `phieu_khach_co_pii.pdf` |
| **PDF.8** | Tier Dispatcher & Eval | "100 file, route tự động; đừng trả phí cả file" | Text density heuristic, **cascade per file**, TEDS/CER/Heading rate | Mixed corpus ngắn |
| **PDF.9** | Long / mixed document ⭐⭐⭐ | "Cẩm nang 80 trang: text + bảng + vài trang scan" | **Per-page routing**, TOC/bookmark, streaming, checkpoint, cost theo trang | Tạo khi tới session (~50–80 trang, hỗn hợp) |

**Pass PDF Track:** Tự vẽ decision tree **theo trang** (không 1 nhãn/file); giải thích được vì sao 2 trang scan không kéo cả 80 trang sang LlamaParse.

### HTML Track (5 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được | Fixture cần |
|---|---|---|---|---|
| **HTML.1** | DOM & Structure | "Trang web có nav/footer/sidebar rác" | DOM tree, semantic tags, `decompose()` pattern | `page_co_nav_footer.html` |
| **HTML.2** | Table in HTML | "Bảng giá trên web" | `<table>` extraction, colspan/rowspan, nested tables | `page_co_bang.html` |
| **HTML.3** | Dynamic Content | "Trang load bằng JS" | Static vs dynamic, khi nào cần headless browser | `page_js_render.html` (mock) |
| **HTML.4** | Clean & Convert | "HTML → Markdown sạch" | markdownify options, heading preservation, link handling | Mixed HTML corpus |
| **HTML.5** | Long site / many pages | "Site chính sách 40 URL, vài trang JS" | Crawl budget; **chỉ headless trang cần JS**; không render cả site | Tạo khi tới session |

### DOCX Track (5 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được | Fixture cần |
|---|---|---|---|---|
| **DOCX.1** | Anatomy | "Bảng rơi cuối file vì paragraphs trước tables" | python-docx internals, paragraph vs table order | `phac_do_co_bang.docx` |
| **DOCX.2** | Style & Heading | "Heading không đúng level" | Style extraction, `Heading 1/2/3` → `#/##/###` | `doc_heading_lon_xon.docx` |
| **DOCX.3** | Embedded Objects | "Có ảnh/chart trong doc" | Image extraction, alt text, khi nào skip | `doc_co_anh.docx` |
| **DOCX.4** | Edge Cases | "Track changes, comments, footnotes" | Revision handling, comment extraction | `doc_co_track_changes.docx` |
| **DOCX.5** | Long document | "Phác đồ 60 trang: text + bảng + ảnh" | Route theo section; OCR ảnh chỉ khi không có alt; header đổi theo chương | Tạo khi tới session |

### Spreadsheet Track (4 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được | Fixture cần |
|---|---|---|---|---|
| **XLSX.1** | Structure | "Merged cells, formulas, multi-sheet" | openpyxl/pandas, merged cell handling, formula vs value | `bang_gia_merged_cell.xlsx` |
| **XLSX.2** | Data vs Knowledge | "Bảng giá = fact, không văn xuôi hóa" | Khi nào embed row, khi nào query structured | `bang_gia_dich_vu.xlsx` |
| **XLSX.3** | CSV & Encoding | "Export PMS có BOM, delimiter khác" | UTF-8 BOM, delimiter detection, pandas options | `clinic_pms_export.csv` |
| **XLSX.4** | Large workbook | "20 sheet, 5.000 hàng — không nhồi hết vào RAG" | Chọn sheet/cột; skip trống; formula vs value; **không** LLM cả file | Tạo khi tới session |

### Plain Text Track (3 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được | Fixture cần |
|---|---|---|---|---|
| **TXT.1** | OCR Output | "Output Tesseract không có structure" | Không giả vờ là MD, line break ≠ paragraph | `ocr_output_raw.txt` |
| **TXT.2** | Markdown Quirks | "MD file có heading gãy, encoding lỗi" | Front matter, broken links, encoding detection | `doc_heading_gay.md` |
| **TXT.3** | Long dump | "OCR 80 trang ra 1 file .txt" | Cắt theo form-feed/heading giả; không 1 Document khổng lồ | Tạo khi tới session |

### Integration Track (2 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được | Fixture cần |
|---|---|---|---|---|
| **INT.1** | Quality Gate | "Parse xong, kiểm tra trước embed" | Empty check, min length, encoding validate | All formats |
| **INT.2** | Unified Dispatcher | "Một cửa vào cho mọi file + mọi đơn vị nhỏ" | Suffix → format; **bên trong file** route theo trang/section/sheet; cascade cost | Mixed corpus + long docs |

---

## L2P-2: ETL / Data Cleaning (3 sessions)

> **Bản chất:** Parse ≠ Clean. Rác vào embed = retrieval fail có hệ thống.

| Session | Tên | Bài toán thực tế | Phải nắm được |
|---|---|---|---|
| **ETL.1** | Noise Types | "Footer lặp, mục lục, dòng trống" | 5+ loại rác phổ biến, vì sao mỗi loại hại retrieval |
| **ETL.2** | Detection & Removal | "Detect rác tự động" | Regex pattern, frequency analysis, heuristic |
| **ETL.3** | Validation Pipeline | "Clean xong, verify trước chunk" | Before/after trace, quality metrics |

---

## L2P-3: Metadata Schema (2 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được |
|---|---|---|---|
| **META.1** | Schema Design | "Chunk từ đâu? Section nào?" | 7+ field, mỗi field: nguồn + ai đọc |
| **META.2** | Enrichment | "Tự động thêm metadata" | Extract from content, infer from path, validate |

---

## L2P-4: Advanced Chunking (4 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được |
|---|---|---|---|
| **CHUNK.1** | Parent-Child | "Tìm child, đọc parent" | Store 2 tầng, retrieval strategy |
| **CHUNK.2** | Contextual | "Chunk thiếu context" | Prepend context, embedding khác |
| **CHUNK.3** | Semantic | "Chunk cắt giữa câu" | Sentence boundary, semantic coherence |
| **CHUNK.4** | Evaluation | "Chunk nào tốt hơn?" | Chunk quality metrics, A/B test |

---

## L2P-5: Session Memory (2 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được |
|---|---|---|---|
| **MEM.1** | State vs Cache | "Memory ≠ Semantic Cache" | Hai khái niệm khác nhau hoàn toàn |
| **MEM.2** | Implementation | "Còn combo?" → biết combo của gì | History window, context injection |

---

## L2P-6: Polish Ship (2 sessions)

| Session | Tên | Bài toán thực tế | Phải nắm được |
|---|---|---|---|
| **SHIP.1** | Router On-demand | "Bật đúng tool đúng lúc" | Conditional transform, cost control |
| **SHIP.2** | Re-ingest | "Doc update, làm sao sync?" | Version tracking, incremental update |

---

## BUILD Gate — trước khi mở Level 3

**Pass BUILD chỉ khi:**
1. Demo clinic RAG tư vấn KH chạy ổn với **dữ liệu thực tế** (không phải file lý tưởng).
2. User **tự vẽ + giải thích** pipeline end-to-end và chỉ ra **5 điểm hay hỏng** (không chỉ 3).
3. **Tự vẽ decision tree** ingest: Free vs Paid vs OCR — **theo trang/section/sheet**, không 1 nhãn/file.
4. **Giải thích được** từng session đã học trong L2P-1 đến L2P-6.
5. Xác nhận **"Đã hiểu, đi tiếp"** sang L3.

---

## Tổng session L2P: ~42 sessions

| Track | Sessions |
|---|---|
| PDF | 9 (kể cả long doc) |
| HTML | 5 |
| DOCX | 5 |
| Spreadsheet | 4 |
| Plain Text | 3 |
| Integration | 2 |
| ETL | 3 |
| Metadata | 2 |
| Chunking | 4 |
| Memory | 2 |
| Polish | 2 |
| BUILD | 1 |
| **Tổng** | **~42** |

**So với cũ:** 6 bước → 37 → **42** (thêm Long document cho mọi format). **Học sâu, không học nhanh.**

Fixture dài (~50+ trang/sheet) **tạo khi tới session Long**, không nhồi vào corpus PDF.1.

---

## Quy tắc cho AI khi user nói "học tiếp" / "session mới" / "tiếp"

1. Đọc **Trạng thái hiện tại** (đầu file này) — hoặc hỏi user nếu lệch.
2. Session mới: **Ctx** (bài toán thực tế / failure mode / edge case) rồi F.
3. Không nhảy session — làm đúng **Session tiếp theo** theo thứ tự trong track.
4. **Phải có fixture file thực tế** cho mỗi session trước khi dạy.
5. Session **💻**: sau ✓F → Mục đích / Failure mode / Data flow ngắn → **DỪNG** → user tự code → review.
6. **Cấm** viết hộ trừ stuck 2 lần / user yêu cầu rõ.
7. Cuối session: stress-test với **edge case** + chờ **"Đã hiểu, đi tiếp"**.
8. Cập nhật bảng **Trạng thái hiện tại** + **Checklist L2P** khi xong session.

### Quy tắc fixture file

- Mỗi session trong L2P-1 **bắt buộc có file thực tế** để thực hành.
- File phải **cover failure mode** của session đó (không phải file hoàn hảo).
- Nếu thiếu fixture → tạo trước khi học (dùng `scripts/generate_l2p1a_clinic_docs.py` hoặc tạo manual).
- Fixture naming: `clinic_<purpose>_<failure_mode>.<ext>` (vd: `clinic_bang_gia_khong_vien.pdf`).

---

## Cách đọc code (dạy user)

```
1. Tìm hàm public / cửa vào (main, parse_documents, split_documents)
2. Input gì? Output gì?
3. Đào từng hàm con khi gặp tên lạ
4. Tóm 1 câu cả file
```

---

## Restart Level 1 — xử lý code cũ

| Lựa chọn | Mô tả |
|---|---|
| **A (khuyên dùng)** | Giữ code trên disk, **không dùng khi dạy** — user rebuild từng file theo S1→S5 |
| **B** | Branch git `archive/l2-wip`, reset `main` về skeleton L1 |
| **C** | Xóa `parser.py`, giữ loader + splitter L1 đơn giản |

User chọn **A** mặc định — AI không xóa file trừ khi user yêu cầu.

---

## Cập nhật tiến độ

Sau mỗi session hoàn thành, AI cập nhật **cùng lúc**:

1. Bảng **Trạng thái hiện tại** ở đầu file này (`Session tiếp theo`, `Đã xong`, `Code trên disk` nếu đổi).
2. Mục **Tiến độ lộ trình** trong `LEARNING_PROFILE.md` (Tổng thể % / Theo Level / Checklist ✓○→ + ngày cập nhật).

```markdown
| **Session tiếp theo** | `P3` + `💻 S3` |
| **Đã xong** | S0, S1, S2 |
```

Chi tiết bắt buộc: rule `.cursor/rules/rag-clinic-python-first-teaching.mdc` → mục **Tiến độ lộ trình**.

---

## Tài liệu liên quan

| File | Vai trò |
|---|---|
| `CLAUDE.md` | Quy tắc dạy AI ↔ user |
| `roadmap_docs/LEARNING_PATH.md` | **File này** — lộ trình + Python map |
| `roadmap_docs/LEARNING_PROFILE.md` | Tiến độ % + hồ sơ học tập |
| `roadmap_docs/RAG_roadmap_spec.md` | Spec kỹ thuật L1–L4 |
| `roadmap_docs/RAG_overview.md` | Kiến trúc RAG tổng quan |
