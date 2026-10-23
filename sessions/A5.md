# A5 — Data vs Knowledge

> Teacher plan trên disk (v2.4): chat chốt invariant thẳng; 3 câu mục 6 = checkpoint **sau khi đã teach**, không phải pre-test.
> A3/A4 đã đưa bảng về **DataFrame + markdown + records**. A5: **có cột/field trong bảng authority → lookup; không có → semantic/embed.**
> Chưa text-to-SQL, chưa semantic router (C6). Chưa LLM trả lời giá trực tiếp từ chunk.

## Mental model 20 giây

**Invariant:** Câu trả lời nằm trong **cột/field** của bảng authority → **lookup**. Không có trong bảng → **semantic** (embed text/policy).

Ví dụ:

- *“Laser CO2 giá bao nhiêu?”* — bảng có cột Giá → lookup (authority Excel/PMS = 4.800.000; PDF 4.500.000 không được “thắng” nếu không phải authority).
- *“HIFU có giảm Diamond không?”* — **nếu** có cột `Giam_Diamond` → lookup; **fixture A5 không có cột đó** → semantic (không bịa từ cột Giá).

Embed cả bảng giá thành chunk rồi đọc số từ retrieval → dễ lẫn nguồn / sai tiền.

```
DataFrame ──┬→ có field cần trả lời → lookup/filter
            └→ không có field (cần mô tả/policy) → records/text → embed

Markdown policy/SOP ──→ chunk + embed (A6 làm sạch sau)
```

**Fixture:** Excel kế toán vs CSV PMS (BOM, delimiter) vs PDF cẩm nang (giá cố ý lệch).

## 1. Bài toán thực tế

Clinic có **nhiều nguồn giá**: Excel kế toán (`clinic_bang_gia_dich_vu.xlsx` — nhiều sheet, Meso Premium ngừng ở sheet `Da_ngung_ban`), export PMS (`clinic_pms_export_gia.csv` — UTF-8 BOM, delimiter có thể `;` hoặc `,`), PDF cẩm nang (Laser **4.500.000**). Nếu embed hết thành chunk chung, bot có thể trả **4.500.000** trong khi quầy tính **4.800.000**.

Production: hệ thống phải **route** — câu tra giá → structured lookup trên nguồn được chọn (metadata `source_authority`); câu mô tả gói/chính sách → RAG embed. Lệch nguồn → escalate / hỏi lại / ưu tiên sheet “active”, không đoán.

## 2. Vị trí trong pipeline

Sau A3/A4 parse → **trước** `build_store` / trước khi user query.

```
.xlsx / .csv  → read_excel / read_csv  → normalize schema (rename)
                    │
                    ├→ price_lookup path (pandas)     → trả lời số (không embed fact table)
                    └→ records → Document per row      → embed (optional: mô tả dịch vụ ngắn)

.pdf markdown / .md policy  → chunker (sẵn)  → embed
```

Tier: **free** (pandas + Ollama embed như hiện tại). Không paid API session này.

## 3. Decision

| Tình huống | Làm gì | Không làm gì |
|---|---|---|
| Câu trả lời **có cột/field** trong bảng authority | `df` filter/lookup; gắn metadata nguồn | Không nhờ LLM đọc chunk embed để “đoán” số |
| Câu trả lời **không có** trong schema bảng (mô tả/policy ngoài bảng) | Embed records hoặc markdown đã clean | Không bịa từ cột Giá; không coi chunk PDF là authority quầy |
| CSV PMS | `pd.read_csv(..., encoding="utf-8-sig", sep=None, engine="python")` | Không hard-code `sep=","` |
| Excel nhiều sheet | Chọn sheet **đang bán**; sheet `Da_ngung_ban` = catalog ngừng, không mix vào giá active | Không `concat` mù mọi sheet |
| PDF vs Excel lệch giá | Metadata `source` + rule ưu tiên (fixture: Excel/PMS = operational; PDF = marketing) — **LEARNING DEMO** chọn tường minh trong code | Không average hai giá |
| Meso Premium | PDF còn dòng; Excel sheet ngừng → lookup phải trả **ngừng bán** nếu tra authority Excel | Không embed row “6.000.000” từ PDF như còn bán |

**Escalation (production):** không match SKU/tên → không bịa số; trả “không thấy trong bảng giá {source}” hoặc chuyển người.

## 4. API surface & Data Contract

### A. CSV — BOM + delimiter tự đoán

**Type Signature:**
```python
import pandas as pd
from pathlib import Path

def read_pms_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(
        path,
        encoding="utf-8-sig",
        sep=None,
        engine="python",
    )
```

- **Return Type:** `pd.DataFrame`
- **Object Anatomy:** `.columns`, `.loc[mask]`, `.iloc[0]`, `df["Ten_dich_vu"]` (tên cột thật sau khi đọc — có thể khác Excel → cần `rename`)
- **Thay thế:** tự mở file đoán `,` vs `;`, tự strip BOM bằng tay.

### B. Excel — sheet giá active

**Type Signature:**
```python
def read_accounting_prices(path: Path, sheet: str = "Bang_gia") -> pd.DataFrame:
    return pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
```

*(Fixture `clinic_bang_gia_dich_vu.xlsx`: xác định đúng tên sheet + `header=k` trên file đó — không copy `header=1` từ A4 merged file.)*

- **Return Type:** `pd.DataFrame`
- **Thay thế:** loop openpyxl cell-by-cell.

### C. Records → embed input

**Type Signature:**
```python
def records_to_documents(
    records: list[dict],
    *,
    source: str,
    text_fields: list[str],
) -> list[Document]:
    ...
```

- **Return Type:** `list[Document]` (`langchain_core.documents.Document`)
- **Object Anatomy:** `Document.page_content` (str), `Document.metadata` (dict — **bắt buộc** có `source`, `kind`: `"price_row"` hoặc `"policy"`)
- **Thay thế:** tự nối chuỗi `"SKU: " + ...` trong vòng lặp không metadata.

Chỉ embed **row cần tìm theo nghĩa** (vd mô tả ghi chú dịch vụ). **Không** embed toàn bộ fact table rồi dùng làm nguồn trả lời số duy nhất.

### D. Lookup số — pandas

**Type Signature:**
```python
def lookup_price(
    df: pd.DataFrame,
    *,
    name_col: str,
    price_col: str,
    query: str,
) -> dict | None:
    """Trả một row khớp (contains case-insensitive) hoặc None."""
```

- **Return Type:** `dict | None` (một record) hoặc `pd.Series` — chốt một kiểu trong code của bạn.
- **Thay thế:** embed + LLM để lấy giá.

### E. Routing đơn giản (user viết — chưa C6)

**Type Signature:**
```python
def route_price_query(query: str) -> Literal["lookup", "semantic"]:
    ...
```

Heuristic fixture-OK: từ khóa `giá`, `bao nhiêu`, `vnđ`, `triệu`, SKU pattern → `lookup`; còn lại → `semantic`.

- **Production:** C6 thay bằng classifier; A5 chỉ cần **if/else minh bạch** + comment vì sao.

## 5. Deliverable + tiêu chí nhận

| | |
|---|---|
| **File** | `src/ingestion/price_routing.py` (tên có thể đổi nếu nối vào module sẵn có — một file, một trách nhiệm) |
| **Input** | `Path` tới fixture; `str` query demo |
| **Output** | Load 2 nguồn → schema gần đồng nhất (`rename`); `route_price_query`; `lookup_price` trả đúng Laser; `records_to_documents` (≥1 row) |
| **Không** | text-to-SQL, Chroma query end-to-end bắt buộc, LLM trả giá |

**Fixture (bắt buộc trong `data/raw/A5/` — nếu thiếu: chạy generator/manifest trong repo hoặc copy từ manifest):**

| File | Cửa / ô vàng |
|---|---|
| `clinic_bang_gia_dich_vu.xlsx` | Laser CO2 = **4_800_000** trên sheet giá active; Meso Premium **ngừng** (sheet `Da_ngung_ban`) |
| `clinic_pms_export_gia.csv` | Đọc được với `utf-8-sig` + `sep=None`; map cột về cùng tên logic với Excel |
| (tham chiếu) PDF **4.500.000** | Giải thích được vì sao **không** dùng chunk PDF làm authority giá quầy |

**`__main__`:** ít nhất 3 query demo in ra `route` + kết quả:

1. `"Laser CO2 giá bao nhiêu?"` → lookup → **4800000** (Excel/PMS authority bạn chọn trong code, ghi comment).
2. `"Meso Premium còn bán không?"` → lookup/structured → phản ánh **ngừng** trên Excel.
3. `"HIFU Face 600 có giảm Diamond không?"` → semantic (không bịa số từ lookup nếu cột không có policy).

**PROVE (session):** trace 1 lookup + 1 failure (delimiter sai nếu bỏ `sep=None`; hoặc trộn sheet ngừng bán). Mini-eval retrieval **không bắt buộc** full golden — A5 chưa đổi corpus embed hàng loạt; nếu bạn embed thử 3 row, ghi before/after 1 câu hỏi semantic.

## 6. 3 câu tự kiểm (trả lời trước khi code)

1. Vì sao embed markdown cả bảng giá có thể trả **sai số** dù retrieval “có vẻ” tìm đúng đoạn? Cho ví dụ Laser 4.500.000 vs 4.800.000.
2. `df.to_dict(orient="records")` dùng khi nào trong A5, và **khi nào không** được coi output đó là cách trả lời câu hỏi giá?
3. `pd.read_csv(..., encoding="utf-8-sig", sep=None, engine="python")` giải quyết **hai lỗi import** thường gặp trên CSV export Việt Nam là gì? Nếu chỉ dùng `sep=","` trên file PMS fixture, chuyện gì có thể xảy ra?
