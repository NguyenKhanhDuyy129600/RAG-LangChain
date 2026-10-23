# A6 — Noise & Cleaning

> Teacher plan trên disk (v2.4): chat chốt invariant thẳng; 3 câu mục 6 = checkpoint **sau khi đã teach**, không phải pre-test.
> A3–A5 đã có text/bảng sạch *tương đối*. A6: **rác lặp / DOM / unicode / heading gãy** lọt chunk → retrieval nhiễu — lọc **trước** embed.
> Chưa OCR scan (A7), chưa PII (A8), chưa quality gate schema (A9).

## Mental model 20 giây

**Invariant:** Thứ **lặp / không phải nội dung** (footer, nav, mojibake, heading gãy) phải **bỏ hoặc sửa trước khi chunk+embed**. Mỗi loại noise → **đúng 1 kỹ thuật**, không nhồi ETL framework.

Ví dụ:

- SOP 5 trang, mỗi trang footer giống nhau → mọi chunk chứa cùng câu footer → retrieval “dính” hotline/marketing thay vì bước SOP.
- HTML chính sách còn `<nav>` → bot trả “Trang chủ | Đặt lịch” بدل điều khoản hủy.

```
parser output (text / HTML / md)
        │
        ▼
   cleaner (A6)  ── before/after trace
        │
        ▼
   chunker → embed (A5: fact số vẫn lookup, không dựa chunk giá)
```

**Fixture**ooter P**:** fDF · HTML nav/footer · heading markdown gãy · (watermark vector = biết giới hạn text layer; scan watermark → A7).

## 1. Bài toán thực tế

Clinic nhét SOP/PDF/HTML vào bot. Tài liệu thật có:

- Footer “Trang i/N — SOP HIFU…” **lặp mọi trang**
- Nav/footer HTML marketing
- Markdown heading thiếu space (`#CẨM NANG` thay vì `# CẨM NANG`)
- Chữ lỗi unicode / mojibake (copy-paste Windows)

Không clean → index đầy nhiễu → câu hỏi policy/SOP lấy nhầm đoạn.

## 2. Vị trí trong pipeline

Sau parser (A1–A4), **trước** chunker / `build_store`.

Tier: **free** (stdlib + bs4 + markdownify + ftfy). Không paid API.

## 3. Decision


| Noise                         | Làm gì                                                                 | Không làm gì                                                                    |
| ----------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Footer / dòng lặp nhiều trang | `Counter` dòng (hoặc normalized line); bỏ dòng xuất hiện ≥ N trang/lần | Không regex tay từng footer khác nhau nếu cùng pattern tần suất                 |
| HTML nav/footer/script        | BeautifulSoup `decompose()` tag rác → `markdownify` phần còn lại       | Không `get_text()` mù giữ nav                                                   |
| Mojibake / unicode xấu        | `ftfy.fix_text` (+ `unicodedata.normalize("NFC", …)` nếu cần)          | Không `replace` thủ công từng ký tự lỗi                                         |
| Heading markdown gãy          | Regex một dòng: `#`+text → `#` + text (đủ fixture)                     | Không viết Markdown parser đầy đủ                                               |
| Watermark **vector** digital  | Text layer thường vẫn đọc được nội dung; ghi nhận giới hạn             | Đừng giả vờ “xóa watermark ảnh” bằng regex trên text sạch — scan watermark = A7 |




## 4. API surface & Data Contract



### A. Frequency filter — footer lặp

```python
from collections import Counter

def drop_repeated_lines(pages: list[str], *, min_pages: int) -> list[str]:
    """pages = text từng trang. Bỏ dòng xuất hiện trên ≥ min_pages trang."""
```

- **Return:** `list[str]` cùng số trang, đã bỏ dòng lặp.
- **Thay thế:** hard-code substring footer.



### B. HTML → markdown sạch

```python
from bs4 import BeautifulSoup
from markdownify import markdownify as md

def html_to_clean_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["nav", "footer", "script", "style"]):
        tag.decompose()
    return md(str(soup))
```

- **Return:** `str` markdown không nav/footer.
- **Thay thế:** strip tag bằng regex.



### C. Mojibake / unicode

```python
import ftfy
import unicodedata

def fix_unicode(text: str) -> str:
    return unicodedata.normalize("NFC", ftfy.fix_text(text))
```



### D. Heading gãy

```python
import re

def fix_broken_md_headings(text: str) -> str:
    # ví dụ: dòng bắt đầu bằng #{1,6} liền chữ → chèn space sau #
    ...
```

- **Fixture:** `clinic_doc_heading_gay.md` — `#CẨM`, `##1.Phạm vi`, `####    heading`.



## 5. Deliverable + tiêu chí nhận


|            |                                                                                                |
| ---------- | ---------------------------------------------------------------------------------------------- |
| **File**   | `src/ingestion/cleaner.py`                                                                     |
| **Input**  | Path / str từ fixture A6                                                                       |
| **Output** | ≥3 hàm clean (footer / HTML / heading); unicode nếu có case; `__main__` **before/after** in ra |
| **Không**  | OCR engine; Presidio; chunker mới; embed bắt buộc                                              |


**Fixture bắt buộc:**


| File                             | Ô vàng                                                                               |
| -------------------------------- | ------------------------------------------------------------------------------------ |
| `data/raw/A6/clinic_sop_footer_lap.pdf` | Extract text theo trang → sau filter, footer lặp **không** còn trong mọi trang |
| `data/raw/A6/clinic_chinh_sach_dat_huy.html` | Sau clean: không còn chuỗi nav kiểu `Trang chủ \| Đặt lịch`; vẫn còn nội dung cọc/hủy |
| `data/raw/A6/clinic_doc_heading_gay.md` | Heading có space sau `#` (ít nhất `# CẨM` / `## 1.` mức fixture) |
| `data/raw/A6/clinic_watermark_vector.pdf` | (tham chiếu) digital text layer ≠ bài toán xóa watermark scan |


**PROVE:** before/after ≥2 fixture; 1 failure mode (vd quên `decompose(nav)` → markdown còn nav).

## 6. 3 câu tự kiểm (sau khi đã teach)

1. Vì sao footer lặp làm hỏng retrieval dù nội dung SOP mỗi trang khác nhau?
2. `decompose("nav")` khác gì chỉ `get_text()` toàn `body`?
3. Heading `#CẨM NANG` gãy ảnh hưởng chunk/heading-aware retrieval thế nào — regex A6 sửa được mức nào?

