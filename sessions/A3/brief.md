# A3 — Tables I (PDF algorithmic)

> Đọc brief → hỏi lại bất cứ chỗ nào chưa hiểu → trả lời 3 câu mục 6 → mới BUILD lần đầu. Khi ôn A3 đã pass, dùng brief như reference, không bắt lặp GATE.
> Không copy `demo_linearize_table.py` (loop ghép record tay = cấm).

## Mental model 20 giây

A3 có **một mục tiêu**: lấy bảng PDF thành `pd.DataFrame` mà vẫn giữ đúng **hàng/cột/ô**.

Ba case cần sống được:
1. **Có viền** → PyMuPDF tìm được bảng → `to_pandas()`.
2. **Không viền** → `lines` không tìm được → fallback Docling → `export_to_dataframe()`.
3. **Bảng kéo qua trang 2 nhưng trang 2 không lặp header** → lấy row thô bằng `extract()`, gắn `columns` của trang 1 rồi `pd.concat()`.

Dù đi nhánh nào, downstream chỉ nhận **một contract: `DataFrame`**. Sau đó mới xuất markdown/records.

## 1. Bài toán thực tế

Clinic: bảng giá PDF. A0 chỉ **né** T1 khi `has_tables` — markdown pipe không kiểm được ô. Bot cần “Laser = **4.500.000**”, “HIFU Body = **15.000.000**”. Sai cột / mất trang 2 = trả sai giá.

A3 lấy **lưới 2D** ra `DataFrame`, rồi mới xuất. Chưa HTML/DOCX/XLSX (A4), chưa embed-vs-lookup (A5).

## 2. Vị trí trong cascade

Đứng **trong** T1/T2 khi trang có bảng. Trước chunk/embed. `build_store` không đổi.

```
PDF (có bảng)
  │
  ▼
find_tables(strategy="lines")
  │ có Table  → T1 algorithmic: tab.to_pandas() / concat trang
  │ rỗng      → T2 Docling: export_to_dataframe
  ▼
pd.DataFrame          ← trạm duy nhất
  ├─ df.to_markdown(index=False)     → context LLM
  └─ df.to_dict(orient="records")    → records
```

## 3. Decision

| Khi nào | Làm gì | Không làm gì |
|---|---|---|
| `strategy="lines"` ra ≥1 bảng | `tab.to_pandas()` (trang có header) | Không `to_markdown` 4LLM làm nguồn giá |
| `lines` rỗng (không viền) | Docling `export_to_dataframe` | Không camelot/tabula; không `"|".join` |
| Trang 2+ không lặp header | `pd.DataFrame(raw, columns=cột_trang_1)` + `pd.concat` | Không `to_pandas()` trang 2 (hàng data thành tên cột) |
| Ô vàng sai | Fail PROVE | Không TEDS full |

**Free:** PyMuPDF + Docling local. Không LlamaParse.

## 4. API surface & Data Contract

Luồng bắt buộc: `PDF → tab/Docling table → pd.DataFrame → markdown + records`.

### A. Tìm bảng có viền — PyMuPDF

**Type Signature:** `page.find_tables(strategy: str = "lines") -> TableFinder`

```python
import pymupdf

with pymupdf.open(path) as doc:
    finder = doc[0].find_tables(strategy="lines")
    tables = finder.tables          # list[Table]
```

- **Return Type:** `TableFinder`.
- **Object Anatomy:** `.tables` → `list` các `Table`. Rỗng `[]` = không kẻ / lattice fail.
- **Thay thế:** tự dò đường kẻ / đếm ô.

### B. Table → DataFrame (trang có header)

**Type Signature:** `Table.to_pandas() -> pd.DataFrame`

```python
tab = finder.tables[0]
df = tab.to_pandas()
# cột: Dịch vụ | Giá (đ) | Công nghệ | Ghi chú
# Laser nằm df["Giá (đ)"]
```

- **Return Type:** `pandas.DataFrame`.
- **Object Anatomy:** `.columns`, `.shape`; hàng = dịch vụ.
- **Thay thế:** loop cell, tự ghép `|`.

Hàng thô (khi trang **không** có header): `tab.extract() -> list[list[str]]` — mọi hàng là data.

### C. Không viền → Docling DataFrame

**Type Signature:** `TableItem.export_to_dataframe(doc: DoclingDocument) -> pd.DataFrame`

```python
from docling.document_converter import DocumentConverter

converter = DocumentConverter()  # một lần
result = converter.convert(path, page_range=(1, 1))
df = result.document.tables[0].export_to_dataframe(doc=result.document)
```

- **Return Type:** `pd.DataFrame` (cùng họ cột với B trên fixture clinic).
- **Object Anatomy:** `result.document.tables` → list; **phải** truyền `doc=result.document`.
- **Thay thế:** tự stream/whitespace parser.

Env Torch (như A0) **trước** import Docling.

### D. Nhiều trang — pandas, không loop chuỗi

**Type Signature:** `pd.concat(dfs: list[pd.DataFrame], ignore_index: bool = True) -> pd.DataFrame`

```python
import pandas as pd

df1 = tab_p0.to_pandas()                 # header thật
raw = tab_p1.extract()                   # trang 2: hàng 1 = HIFU Body, không phải header
df2 = pd.DataFrame(raw, columns=df1.columns)
df = pd.concat([df1, df2], ignore_index=True)
```

- **Return Type:** `pd.DataFrame`.
- **Thay thế:** tự `append` list-of-list.

`to_pandas()` trên trang 2 của `clinic_bang_gia_2_trang.pdf` biến **HIFU Body / 15.000.000** thành **tên cột** — mất ô vàng.

### E. Xuất — không viết markdown tay

```python
md = df.to_markdown(index=False)           # str
records = df.to_dict(orient="records")     # list[dict]
```

- **Return Type:** `str` và `list[dict]`.
- **Thay thế:** `"|".join`, loop `f"{col}: {val}"` (file `demo_linearize_table.py` là phản ví dụ).

Schema: `df.rename(columns=...)` / `df.assign(...)` nếu tên cột lệch. Chỉ pandas.

### F. Hàm BẠN viết

**Type Signature (gợi ý):** `extract_pdf_tables(path: Path, converter: DocumentConverter) -> pd.DataFrame`

`if` `lines` có bảng → nhánh B/D; else → nhánh C. Không xử lý cell cấp thấp.

Cấm API ngoài mục 4.

## 5. Deliverable + tiêu chí nhận

| | |
|---|---|
| File | `src/ingestion/tables.py` |
| Input | `Path` PDF bảng |
| Output | `DataFrame`; in markdown + records; ô vàng đúng |
| Cắm | PDF có bảng: dispatcher dùng `df.to_markdown(index=False)` thay 4LLM làm nguồn bảng |

| Fixture | Nhánh | Ô vàng |
|---|---|---|
| `clinic_bang_gia_co_vien.pdf` | lines → `to_pandas` | Laser **4.500.000** |
| `clinic_bang_gia_khong_vien.pdf` | lines rỗng → Docling | Laser **4.500.000** |
| `clinic_bang_gia_2_trang.pdf` | lines + concat | Laser **4.500.000** và HIFU Body **15.000.000** |

**Nhận:** 3/3 ô vàng đúng; không markdown tay; không camelot. `__main__`: in `source | nhánh | laser_ok | hifu_body_ok | n_rows`.

## 6. 3 câu tự kiểm (trả lời trước khi code)

1. `clinic_bang_gia_co_vien.pdf`: `strategy="lines"` ra bao nhiêu `Table`? `to_pandas` có cột nào chứa `4.500.000`? Vì sao không lấy 4LLM markdown làm nguồn giá?
2. `clinic_bang_gia_khong_vien.pdf`: `lines` ra gì? Hàm Docling nào ra `DataFrame`? Tham số `doc=` bắt buộc vì sao? Vì sao cấm `"|".join`?
3. Trang 2 `clinic_bang_gia_2_trang.pdf`: gọi `to_pandas()` thì **HIFU Body 15.000.000** đi đâu? Hai hàm pandas nào giữ hàng đó + dính với trang 1?

Phản ví dụ: “4LLM đã vẽ bảng Markdown thì A3 xong” — sai; A3 cần ô kiểm được trên `DataFrame`.
