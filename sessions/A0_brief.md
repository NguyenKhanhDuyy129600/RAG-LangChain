# A0 — Cascade Skeleton (học lại 2026-08-17)

> Đọc xong brief → trả lời 3 câu tự kiểm (mục 6) → mới code.
> Credit pass 2026-08-16 không tính. Viết lại `dispatch_pdf`, **không copy** `dispatcher.py` cũ.

## 1. Bài toán thực tế

Clinic không ingest một loài file. Họ nhận hỗn hợp: bảng giá digital, phiếu scan, form điền, brochure 2 cột, file hỏng. **Sai loài = sai giá / lộ PII / trả phí oan.**

Không có dispatcher thì chỉ còn hai thái cực xấu: mọi file đi Docling (chậm, GPU/CPU), hoặc lỡ gửi cả file vào LlamaParse (trả phí cả đơn vị không cần). Session sau (bảng, OCR, PII) cũng không có chỗ cắm — chỉ biết nhét thêm `if`.

A0 dựng **xương 4 tầng**. Chưa OCR thật, chưa gọi LlamaParse, chưa trích bảng mới.

## 2. Vị trí trong cascade / pipeline

Đơn vị A0 = **trang 0 của 1 PDF** (file dài / per-page = A10). Dispatcher đứng **sau** “có path file”, **trước** chunk/embed. `build_store.py` không đổi session này.

```
PDF (page 0)
  │
  ▼
T0  GATEKEEPER     probe loài (~0đ, <10ms)
  │ form / broken  → SKIP, không ingest bot
  │ scan           → nhảy T2 OCR (A0 = STUB, không chạy Tesseract)
  │ digital        → xuống T1
  ▼
T1  FAST           pymupdf4llm (FREE, ms)
  │ quality_gate PASS → DONE
  │ FAIL (rỗng / "picture text") hoặc T0 thấy bảng (hành vi A2 cũ)
  ▼
T2  LOCAL DL       Docling (FREE, giây) — layout đã có từ A2
  │ quality_gate PASS → DONE
  │ FAIL
  ▼
T3  PAID           LlamaParse (A0 = STUB: ghi "would pay", cấm gọi API)
```

Output dispatcher (markdown hoặc skip) mới được phép đi chunker.

## 3. Decision

| Khi nào | Làm gì | Không làm gì |
|---|---|---|
| T0 form / broken | Dừng. `ok=False` | Không `to_markdown`, không Docling, không API |
| T0 scan | T2 stub OCR | Không giả vờ T1 (0 text layer) |
| T1 gate pass | Dừng, FREE/ms | Không Docling “cho chắc” |
| T1 gate fail hoặc có bảng (A2 cũ) | T2 Docling | Không nhảy T3 khi T2 chưa chạy |
| T2 gate fail | T3 stub | Không gọi `LLAMA_CLOUD_API_KEY` |
| HTML/DOCX/XLSX | Ngoài A0 | Đừng viết parser format khác |

**Free vs paid:** T0–T2 luôn FREE. T3 mới trả phí — A0 không được phát sinh 1 đồng. Escalate = **đơn vị đang xét** (trang 0), không phải cả file.

**Cắm code cũ:** probe (A1) = T0; `gate_markdown` + Docling (A2) = T1/T2. Giữ shortcut `find_tables()` → T2. Không thêm logic bảng mới (A3).

## 4. API surface & Data Contract

Mỗi hàm dưới đây **thay thế** việc tự viết probe/parser/gate. Bạn chỉ viết waterfall `if/return`.

### A. `dataclasses.dataclass` — output có tên field, không f-string

**Type Signature**

```python
from dataclasses import dataclass

@dataclass
class DispatchResult:
    source: str          # tên file
    unit: str            # "page-0"
    species: str         # "digital" | "scan" | "form" | "broken"
    tier: str            # "T0" | "T1" | "T2" | "T3"
    ok: bool
    markdown: str | None
    skip_reason: str | None
    cost: str            # "FREE/<10ms" | "FREE/ms" | "FREE/sec" | "PAID-stub"

r = DispatchResult("a.pdf", "page-0", "form", "T0", False, None, "form", "FREE/<10ms")
print(r.tier, r.ok, r.skip_reason)  # T0 False form
```

- **Return Type:** `DispatchResult` (dataclass instance).
- **Object Anatomy:** đọc `r.tier`, `r.ok`, `r.species`, `r.skip_reason`, `r.cost` — không parse chuỗi in.
- **Thay thế:** `print(f"{stem}->Digital")` rồi session sau không biết cắm cửa.

### B. Probe T0 — đã có sẵn, tái dùng

**Type Signature:** `probe_pdf(path: Path) -> str`

```python
from pathlib import Path
from ingestion.common import probe_pdf

species = probe_pdf(Path("data/raw/A0/clinic_form_fillable.pdf"))
# "form" | "scan" | "digital" | "broken"
```

- **Return Type:** `str` — một trong 4 loài trên.
- **Object Anatomy:** primitive `str`; không có `.tables`. Bảng dùng API C.
- **Thay thế:** tự mở PDF, tự đếm field/chữ/ảnh.

File hỏng: hàm đã `except pymupdf.FileDataError` → `"broken"` (A1).

### C. Có bảng? — shortcut A2, không phải bài A3

**Type Signature:** `page_has_tables(path: Path) -> bool`

```python
from ingestion.common import page_has_tables

has_table = page_has_tables(Path("data/raw/A0/clinic_bang_gia_co_vien.pdf"))  # True
```

- **Return Type:** `bool`.
- **Thay thế:** tự loop cell / tự viết detector bảng. Bên trong lib: `page.find_tables().tables`.

Truthy → digital-có-bảng: **bỏ T1**, vào T2.

### D. T1 — pymupdf4llm (đã dùng A2)

**Type Signature:** `pymupdf4llm.to_markdown(docpath: str, pages: list[int] | None = None) -> str`

```python
import pymupdf4llm
md = pymupdf4llm.to_markdown(str(pdf_path), pages=[0])
```

- **Return Type:** `str` (markdown trang 0).
- **Object Anatomy:** primitive `str`. Gate fail nếu rỗng hoặc chứa `"<!-- Start of picture text -->"`.
- **Thay thế:** tự `get_text()` rồi ghép markdown tay.

### E. Quality gate — tái dùng, không viết gate mới (A9)

**Type Signature:** `gate_markdown(md: str) -> bool`

```python
from ingestion.common import gate_markdown
ok = gate_markdown(md)  # False nếu rỗng hoặc có "<!-- Start of picture text -->"
```

- **Return Type:** `bool`.
- **Thay thế:** tự `if not md` / tự tìm chuỗi picture-text rải rác trong dispatcher.

### F. T2 — Docling (đã có A2)

**Type Signature:** `docling_to_markdown(converter: DocumentConverter, path: Path) -> str`

```python
from docling.document_converter import DocumentConverter
from ingestion.parser import docling_to_markdown

converter = DocumentConverter()  # tạo MỘT LẦN ngoài vòng lặp file
md = docling_to_markdown(converter, pdf_path)
```

- **Return Type:** `str` (markdown).
- **Object Anatomy:** primitive `str`. Converter giữ ngoài loop — không `DocumentConverter()` mỗi file.
- **Thay thế:** tự OCR / tự đọc layout.

Scan ở A0 **không** gọi hàm này: stub `ok=False`, `skip_reason="ocr-stub"`, `cost="FREE/sec"`, `markdown=None`.

### G. Ghi file khi ok — đã có

**Type Signature:** `write_md_file(path: Path, content: str) -> None`  
Đường ra: `cal_md(pdf_path: Path) -> Path` → `data/processed/<stem>.md`

```python
from ingestion.common import cal_md, write_md_file
write_md_file(cal_md(pdf_path), md)
```

- **Return Type:** `None`. Chỉ gọi khi `ok=True`.

### H. T3 stub — không import LlamaParse

**Type Signature:** tự viết hàm nhỏ trả `DispatchResult` với `tier="T3"`, `ok=False`, `skip_reason="paid-stub"`, `cost="PAID-stub"`.

- **Thay thế:** gọi API trả phí “cho chắc”.

### I. Hàm BẠN phải viết

**Type Signature:** `dispatch_pdf(path: Path, converter: DocumentConverter) -> DispatchResult`

Waterfall T0→T1→T2→T3. Pass thì `write_md_file`. `__main__`: lặp 7 fixture, `print` `source | species | tier | ok | cost | skip_reason`.

Cấm dùng API không nằm mục 4.

## 5. Deliverable + tiêu chí nhận

| | |
|---|---|
| File | `src/ingestion/dispatcher.py` (viết lại `dispatch_pdf`) |
| Input | `Path` tới PDF |
| Output | `DispatchResult`; nếu `ok` thì markdown tại `data/processed/<stem>.md` |
| Chạy trên | 7 fixture dưới — cover failure, không chọn file đẹp |

Metric A0 = **routing accuracy**, không phải Ragas (store chưa nối):

| Fixture | species | tier | ok | ghi chú |
|---|---|---|---|---|
| `clinic_digital_simple.pdf` | digital | T1 | True | FREE/ms |
| `clinic_form_fillable.pdf` | form | T0 | False | không ghi md từ form |
| `clinic_scan_mo.pdf` | scan | T2 | False | ocr-stub, chưa Tesseract |
| `clinic_brochure_laser.pdf` | digital | T2 | True | T1 fail picture-text → Docling |
| `clinic_bang_gia_co_vien.pdf` | digital | T2 | True | `find_tables` → Docling |
| `corrupted_clinic.pdf` | broken | T0 | False | FileDataError |
| `clinic_cam_nang_2cot.pdf` | digital | T1 hoặc T2 | True | tùy gate/bảng — không T3 |

**Nhận:** 7/7 đúng species+tier+ok; T3 không gọi mạng; không đụng HTML/DOCX. In bảng `source | species | tier | ok | cost`.

## 6. 3 câu hỏi tự kiểm (trả lời trước khi code)

1. Trace `clinic_digital_simple.pdf`: T0 trả species gì? Hàm T1 nào chạy? `gate_markdown` pass hay fail? `DispatchResult.tier` / `ok` / `cost` / `markdown` (None hay có chữ)?
2. Trace `clinic_form_fillable.pdf`: T0 trả gì? Ba hàm nào **cấm** chạy (`to_markdown`, `docling_to_markdown`, T3)? Vì sao skip ở T0 chứ không parse rồi lọc sau?
3. Trace `clinic_brochure_laser.pdf`: T1 có chạy không? Vì sao gate fail? Escalation tới tier nào, cost còn FREE không? Điều kiện **duy nhất** nào mới được vào T3 stub?

Phản ví dụ (đừng mắc): “Có text layer = luôn xong ở T1” — sai, brochure có chữ nhưng layout hỏng.
