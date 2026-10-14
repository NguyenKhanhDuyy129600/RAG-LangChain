# A4 — Tables II (HTML / DOCX / XLSX)

> Đọc brief → hỏi lại bất cứ chỗ nào chưa hiểu → trả lời 3 câu mục 6 → mới BUILD.
> Cùng trạm A3: **Tool Object → DataFrame → markdown + records**. Không parse XML/HTML tay. Không embed (A5).
> A3 leftover (không chặn A4): dispatcher PDF bảng chưa gọi `extract_pdf_tables` — xử lý như technical debt, không biến thành lý do học lại A3.

## Mental model 20 giây

A4 **không phải ba bài riêng HTML/DOCX/XLSX**. Nó dạy cùng một pattern:

`nhiều format khác nhau → adapter phù hợp từng format → pd.DataFrame → cùng downstream`

Mỗi format chỉ có **một failure mode chính** cần hiểu:
- HTML: một file có thể ra **nhiều DataFrame** / header nhiều tầng → phải chọn đúng bảng.
- DOCX: bảng nằm **xen giữa paragraph** → phải giữ đúng thứ tự khối.
- XLSX: title merged / formula → phải chọn đúng header và lấy **giá trị đã tính** khi có cache.

Mục tiêu không phải thuộc ba thư viện; mục tiêu là nhìn ra **format-specific parser, common data contract**.

## 1. Bài toán thực tế

Cùng bảng giá clinic nhưng **không nằm PDF**: web (`colspan`/`rowspan` + bảng lồng), phác đồ DOCX (bảng **xen** đoạn văn), Excel kế toán (ô gộp + công thức Gold −10%, Laser **4.800.000** ≠ PDF **4.500.000**).

Parse sai: HTML dính header 2 tầng; DOCX lấy `paragraphs` rồi mới `tables` → bảng rơi **cuối** file; Excel ra công thức `=C3*0.9` thay vì số, hoặc title merged thành tên cột.

## 2. Vị trí trong cascade

T1 algorithmic, theo **đuôi file**. Trước chunk/embed. PDF bảng = A3, không làm lại.

```
.html  → pd.read_html          → list[DataFrame] → chọn bảng giá
.docx  → Document + iter_inner_content → Table → DataFrame (đúng chỗ xen paragraph)
.xlsx  → pd.read_excel + openpyxl data_only → DataFrame
         ▼
pd.DataFrame  ├→ df.to_markdown(index=False)
              └→ df.to_dict(orient="records")
```



## 3. Decision


| Khi nào      | Làm gì                                                                       | Không làm gì                                                    |
| ------------ | ---------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `.html`      | `read_html`; **chọn** bảng giá (có Laser), bỏ bảng lồng/cọc                  | Không `BeautifulSoup` + `td` tay; không `concat` cả 3 bảng HTML |
| `.docx`      | `iter_inner_content()` — gặp `Table` thì ra DataFrame                        | Không `doc.paragraphs` rồi mới `doc.tables`                     |
| `.xlsx`      | `read_excel` (header đúng hàng) + `data_only=True` cho **giá trị** công thức | Không parse OOXML; không tự bung `merged_cells`                 |
| Cột lệch tên | `df.rename` / `df.assign`                                                    | Không loop cell đổi chữ                                         |


**Free.** Không headless browser, không LlamaParse. A5 mới quyết embed vs lookup.

## 4. API surface & Data Contract



### A. HTML — `pd.read_html` (tự colspan/rowspan)

**Type Signature:** `pd.read_html(io: str | Path, **kwargs) -> list[pd.DataFrame]`

```python
import pandas as pd
dfs = pd.read_html("data/raw/A4/clinic_bang_gia_web.html")
# dfs[0] = bảng giá (MultiIndex cột vì thead 2 hàng)
# dfs[1], dfs[2] = bảng lồng / cọc — không phải bảng giá
```

- **Return Type:** `list[pd.DataFrame]` — **không** phải một DataFrame.
- **Object Anatomy:** `len(dfs)`; `dfs[0].columns` (có thể MultiIndex); `dfs[0]["Giá buổi lẻ"]` hoặc flatten rồi `rename`.
- **Thay thế:** tự đọc `colspan`/`rowspan` / nested `<table>`.

Fixture này `read_html` ra **3** bảng. Bạn `if` chọn bảng có Laser / cột giá — không dán cả list.

Flatten MultiIndex (pandas, không loop chữ ô):

```python
df.columns = ["_".join(str(x) for x in col if str(x) != "nan").strip() for col in df.columns.values]
```

(Nếu IDE khó: `df = df.droplevel(0, axis=1)` khi hàng trên trùng — thử trên fixture, giữ cách nào ra cột kiểm được `4.500.000`.)

### B. DOCX — thứ tự khối + Table → DataFrame

**Type Signature:** `Document(path) -> Document`  
`Document.iter_inner_content() -> Iterator[Paragraph | Table]`

```python
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

doc = Document(path)
for block in doc.iter_inner_content():
    if isinstance(block, Table):
        ...  # ra DataFrame
    elif isinstance(block, Paragraph):
        ...  # text, giữ thứ tự
```

- **Return Type:** iterator lẫn `Paragraph` và `Table` **đúng chỗ trong file**.
- **Object Anatomy:** `isinstance(block, Table)`; `doc.tables` = list mọi bảng (mất thứ tự xen paragraph).
- **Thay thế:** `for p in doc.paragraphs` rồi `for t in doc.tables` → bảng rơi cuối.

python-docx **không** có `table.to_pandas()`. Helper chuẩn (dùng nguyên, không invent XML):

```python
def docx_table_to_df(table: Table) -> pd.DataFrame:
    rows = [[cell.text for cell in row.cells] for row in table.rows]
    return pd.DataFrame(rows[1:], columns=rows[0])
```

Hàm này thay `table.to_pandas()` (lib không có). Cấm parse `word/document.xml`.

### C. XLSX — giá trị, không công thức; merged để lib lo

**Type Signature:** `pd.read_excel(io, sheet_name=0, header=1, engine="openpyxl") -> pd.DataFrame`

Hàng 0 fixture = title merged `A1:E1` — `header=1` lấy hàng SKU/Tên/Giá lẻ.

```python
df = pd.read_excel(
    "data/raw/A4/clinic_bang_gia_merged_cell.xlsx",
    sheet_name="Bang_gia_merged",
    header=1,
    engine="openpyxl",
)
```

- **Return Type:** `pd.DataFrame`.
- **Object Anatomy:** `.columns` (`SKU`, `Tên`, `Giá lẻ`, …); Laser kế toán **4800000** (không phải 4.500.000).
- **Thay thế:** unzip xlsx / đọc XML merged.

Công thức (`=C3*0.9`) — **giá trị đã tính**:

```python
from openpyxl import load_workbook
wb = load_workbook(path, data_only=True)   # True = value; False = công thức
ws = wb["Bang_gia_merged"]
# ws.merged_cells  → biết ô gộp (B6:C6); không tự bung range
```

- **Return Type:** `Workbook` / `Worksheet`.
- **Object Anatomy:** `ws["D3"].value` (số nếu file có cache); `ws.merged_cells.ranges`.
- **Thay thế:** tự parse `=C3*0.9`.

`data_only=True` chỉ có số nếu Excel đã từng mở và cache. `NaN` ở cột Gold = failure mode (chưa cache) — ghi nhận, không viết engine công thức.

Sheet `Da_ngung_ban`: Meso ngừng — A4 **đọc được** sheet; quyết giá nào đúng = A5.

### D. Xuất — như A3

```python
md = df.to_markdown(index=False)
records = df.to_dict(orient="records")
```



### E. Hàm BẠN viết

**Type Signature:** `extract_table(path: Path) -> pd.DataFrame`

`if suffix == ".html"` / `".docx"` / `".xlsx"`. Chỉ điều kiện + chọn bảng/sheet + `rename`. Cấm API ngoài mục 4.

## 5. Deliverable + tiêu chí nhận


|        |                                                                   |
| ------ | ----------------------------------------------------------------- |
| File   | `src/ingestion/tables.py` (thêm nhánh HTML/DOCX/XLSX, giữ PDF A3) |
| Input  | `Path`                                                            |
| Output | `DataFrame` + markdown/records                                    |
| Không  | camelot, BeautifulSoup-td, XML, browser, embed                    |



| Fixture                            | Cửa                        | Ô vàng / bằng chứng                                                                               |
| ---------------------------------- | -------------------------- | ------------------------------------------------------------------------------------------------- |
| `clinic_bang_gia_web.html`         | `read_html`, chọn bảng giá | Laser **4.500.000** (cột VND). Không trộn bảng cọc                                                |
| `clinic_phac_do_co_bang.docx`      | `iter_inner_content`       | Có bảng `Tuần` / `Liều`; in thứ tự khối: paragraph **trước và sau** table (không phải table cuối) |
| `clinic_bang_gia_merged_cell.xlsx` | `read_excel` `header=1`    | Laser **4800000** (kế toán). Title merged không thành 1 cột dữ liệu                               |


`__main__` thêm 3 file: `source | format | n_rows | gold_ok`.

## 6. 3 câu tự kiểm (trả lời trước khi code)

1. `pd.read_html` trả về kiểu gì? Vì sao fixture này ra >1 DataFrame? Bảng nào là bảng giá? Vì sao không tự đọc `colspan`?
2. DOCX: chỉ `doc.paragraphs` rồi `doc.tables` thì bảng nằm đâu trong output? API nào giữ bảng xen giữa hai đoạn? `docx_table_to_df` thay hàm nào mà python-docx không có?
3. Excel: `header=0` vs `header=1` khác nhau chỗ nào trên file này? `data_only=True` để lấy gì? Laser 4.800.000 vs PDF 4.500.000 — A4 làm gì, A5 mới làm gì?

Phản ví dụ: “`doc.tables[0]` là đủ cho DOCX” — đủ lưới, **mất chỗ** bảng trong văn bản.