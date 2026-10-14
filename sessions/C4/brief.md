# C4 — Re-ingest & Versioning

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: **Ingest → store** — cập nhật tài liệu không embed lại cả kho.
> Trước: [`../C3/brief.md`](../C3/brief.md). Sau: [`../C5/brief.md`](../C5/brief.md).
> Metadata nền: [`../A9/brief.md`](../A9/brief.md) (7 field). C4 thêm hash + id ổn định + upsert.

| File | Việc |
|---|---|
| [`OVERVIEW.md`](OVERVIEW.md) | Vì sao incremental; sha256; liên hệ metadata A9 |
| [`IMPLEMENTATION.md`](IMPLEMENTATION.md) | Hash + stable id + Chroma upsert; chỉ file đổi |

Không implement `qty×price` (Auto Fill). Không đổi schema quality A9 — **bổ sung** phiên bản.
