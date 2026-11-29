# Bundle Pipeline — Lộ trình refactor

> Mục tiêu: mỗi stage đọc/ghi artifact riêng, không re-compute, metadata chảy đúng.
> Quyết định đã chốt: **route stage tính sẵn `pages[]` cho mỗi block** (option A), chunk chỉ đọc.

## Pipeline mục tiêu

```
STAGE 1 — PARSE                     STAGE 2 — ROUTE                    STAGE 3 — CHUNK
PDF ──► bundle{doc_id, md_sha256,   bundle + .md ──► route_table ──►   bundle{pages+blocks}
        pages[]} + <doc_id>.md      build_replacement_text             ──► documents_from_blocks
                                                                    ──► parents / children / parent_store
                                                                    ──► embed → Chroma
```

- `.md` = byproduct để đọc mắt + input của route (offset `start/end` tính trên nó). Sau route không ai đọc nữa.
- Bundle = **source of truth** cho chunking.

## Schema bundle

File: `data/processed/bundles/<doc_id>.bundle.json`

```json
{
  "version": 1,
  "doc_id": "services_hai_bang_khac_nghia",
  "source_file": "services_hai_bang_khac_nghia.pdf",
  "md_sha256": "<sha256 của text .md đã join>",
  "created_by": {"parse": "<iso>", "route": null},
  "pages": [
    {
      "page": 0,
      "text": "...",
      "metadata": {"source": "...", "tier": "...", "species": "...", "pii_ok": true}
    }
  ],
  "blocks": null
}
```

Sau route, `blocks` là list:

```json
{
  "type": "sql_catalog",
  "text": "[BẢNG DỮ LIỆU SQL: services]\n...",
  "sql_table": "services",
  "reason": "Khớp đủ cột core",
  "start": 1523,
  "end": 2890,
  "pages": [0]
}
```

`pages` trong block = list page mà block span qua (thường 1 phần tử; narrative gap có thể 2).

## Block → page mapping (tính ở route stage)

`.md` assemble theo format cố định: `<!-- page-N -->\n\n{text}` join bằng `\n\n---\n\n`.
→ offset của mỗi page suy ra được từ `pages[]`, không cần parse marker.

Thuật toán trong `materialize_blocks` (hoặc hàm riêng `block_pages(start, end, page_offsets)`):

1. `page_offsets[i]` = char offset của page i trong md (tính 1 lần từ pages[]).
2. Block `[start, end)` → page chứa `start` = `pages[0]`; nếu `end` vượt page sau → append tiếp.
3. Lưu `pages: [...]` vào block dict trước khi ghi bundle.

## Các bước implement (theo thứ tự)

### B1 — Module bundle: schema + load/save

File mới: `src/ingestion/bundle.py`

- `Bundle` pydantic model (version, doc_id, source_file, md_sha256, created_by, pages, blocks)
- `BlockModel` pydantic model (type, text, sql_table, reason, start, end, pages)
- `save_bundle(bundle, path)` — atomic write (`.tmp` → rename)
- `load_bundle(path)` — validate + trả model
- `bundle_path(doc_id) -> Path` → `data/processed/bundles/<doc_id>.bundle.json`
- `page_offsets(pages_texts, md_text) -> list[int]` — helper tính offset page trong md

### B2 — Parse stage ghi bundle

Sửa `scripts/ingest_public_exports_to_md.py` và `src/ingestion/dispatcher_pdf.py` (`build_ledger`):

- Sau khi có `contents` + `pages`: build bundle `{doc_id=stem, md_sha256=sha256(joined_md), pages}`
- `blocks: null`, `created_by.parse = now`
- Vẫn ghi `.md` như cũ (byproduct)
- `pages.json` cũ: **bỏ** (bundle thay thế). Cần migrate/xóa 10 file hiện có.

### B3 — Route stage append blocks vào bundle

Sửa `src/ingestion/table_route_exec.py`:

- `materialize_blocks` trả `list[Block]` dataclass → thêm bước convert sang `BlockModel` dict, kèm `start/end` (đã có trong contract) và `pages` (gọi `block_pages`)
- `execute_markdown_file` sau khi có blocks: `load_bundle(doc_id)` → set `blocks` + `created_by.route` → `save_bundle`
- `write=True` hiện ghi đè `.md` in-place → **đổi**: không ghi đè md gốc; nếu cần routed text ghi `<doc_id>.routed.md` riêng (quyết định: giữ hay bỏ — đề xuất bỏ, routed_text recover từ blocks)
- `review_queue.json`: review items đã nằm trong `blocks` (type=review + reason) → queue json generate on-demand hoặc giữ append nhưng dedupe theo `(doc_id, start, end)`

### B4 — Chunk stage đọc bundle

Sửa `src/ingestion/chunker.py`:

- `documents_from_blocks(bundle: dict | Bundle, default_meta=None)` — input đổi từ `(blocks, ingest_meta)` sang bundle
- Merge meta: `pages_meta[block.pages[0]]` + `block_type` + `sql_table` + `pages` list + `page`
- **Giữ nguyên**: skip review sau enumerate (để `bi` ổn định), sql_catalog = 1 parent, narrative split heading, `parent_store`
- `chunk_bundle(bundle_path, default_meta=None)` — entry mới đọc file → documents
- `chunk_after_execute` giữ cho compat: execute → build bundle tạm → chunk

### B5 — Migrate dữ liệu hiện có

- 10 file `data/processed/pages/*.pages.json` + `*.md` → script migrate 1 lần:
  - parse lại pages.json → bundle(pages, blocks=null)
  - chạy route trên .md → append blocks
- Hoặc đơn giản: xóa pages.json cũ, re-run parse+route trên `data/public/exports` (sạch hơn, PDF gốc còn đó)

### B6 — Dọn dẹp

- `cal_pages_json` trong `common.py` → đổi trỏ bundle path hoặc xóa
- `REVIEW_QUEUE_PATH` logic → xem lại sau B3
- Test: `chunker.py __main__` demo → đổi sang đọc bundle

## Nguyên tắc bất biến

- **Thứ tự `blocks[]` cố định** (sort theo `start`) — `parent_id = {doc_id}::b{bi}::p{j}` phụ thuộc index; ai reorder là Chroma duplicate.
- **Skip review SAU enumerate**, không filter trước — giữ `bi` ổn định.
- **Atomic write** mọi artifact JSON.
- **`md_sha256`** phát hiện md đổi → bundle stale → re-route.
- Child metadata = `{**parent.metadata, parent_id, child_id}` — không thêm field mới ở child.

## Quyết định đã chốt (sau implement B1–B6)

- `.md` gốc **immutable** — `write=True` ghi `<stem>.routed.md` riêng
- `review_queue.json` **bỏ** — review items generate on-demand qua `collect_review_items()` quét bundles
- Review resolution = `bundle.overrides`: key `"{page}:{start}"` (start = offset local trong page text; legacy whole-file = `str(start)`), value `{"route": "sql"|"review"|"narrative", "sql_table": ..., "reason": ...}` — route stage áp trước `route_table`, deterministic, không bị re-route ghi đè
- Route **per-page**: `materialize_blocks` chạy trên `pages[].text`, block gán `pages=[N]` ngay; `start/end` là offset LOCAL trong page — md joined chỉ là byproduct, route không cần marker
- Block review lưu `source_markdown` = bảng gốc để người review đọc lại
- `cal_pages_json`/`pages.json`/`pages/` dir đã xóa
- Chroma docs cũ (parent_id format cũ) → cần re-ingest một lần nếu muốn metadata mới
