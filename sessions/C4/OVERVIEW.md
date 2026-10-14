# C4 — Re-ingest & Versioning · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: **Versioning / incremental ingest**. Trước: [`../C3/brief.md`](../C3/brief.md). Sau: [`../C5/brief.md`](../C5/brief.md).
> Cross: metadata A9 — [`../A9/brief.md`](../A9/brief.md).

## A. Big Picture

**Doanh nghiệp đang giải:** SOP đổi một đoạn — nếu xóa cả collection rồi embed lại hàng trăm file thì chậm, tốn tiền, dễ downtime. Cần **biết file nào đổi** → chỉ re-embed file đó (upsert theo id ổn định).

**C4 nằm đâu:** sau khi đã có ingest + metadata (A9) + store (và ideally API/C2). **Trước** HIS SQL (C5).

```
File trên đĩa
   → sha256
   → so với bản đã index
        │
        ├── giống → skip embed
        └── khác  → ★ C4 upsert chunks (id ổn định)
```

**Nếu không có C4:** mỗi lần “sync” = full rebuild hoặc quên cập nhật → bot trả SOP cũ.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C4** | A9: quality + 7 field provenance. Ingest thường add documents; chưa theo dõi phiên bản nội dung. |
| **Vấn đề** | Không biết “đã index bản nào”; đổi file → trùng chunk hoặc sót bản mới. |
| **C4 thêm** | `sha256` nội dung + **stable document/chunk id** + upsert; chỉ xử lý file hash đổi. |
| **Sau C4** | Re-ingest incremental. Chưa ACL theo metadata (C7). |

```
TRƯỚC                         SAU C4
ingest lại cả kho             hash → chỉ file đổi → upsert
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C4 |
|---|---|---|---|
| Vào | Bytes/path file | Tính sha256 | Không qty×price |
| Xử lý | So hash đã lưu (meta/DB nhẹ) | Quyết định skip / re-embed | Không đổi luật quality A9 |
| Ra | Chunks upsert theo id ổn định; meta có hash/version | — | Không full CDC enterprise |

**A9 vs C4**

| | A9 | C4 |
|---|---|---|
| Focus | Chất lượng text + 7 field nguồn | Phiên bản nội dung + incremental |
| Field | source, unit, tier… | + content hash / version tín hiệu |

---

## D. Connection Map

| Liên hệ | Vì sao dính C4 |
|---|---|
| **A9** | Metadata provenance là nền; C4 gắn thêm dấu phiên bản/hash. |
| **C1 `/ingest`** | Endpoint có thể gọi sync incremental. |
| **C2** | Upsert vào Chroma server. |
| **C7** | ACL metadata khác bài — không gộp. |
| **A11/B3** | Đổi SOP → eval có thể đổi; chạy lại harness khi cần. |

---

## E. Production Reality

**Phổ biến:** content hash, etag, cursor sync; upsert/delete stale ids; job định kỳ.

**C4 mức tối thiểu:** sha256 + stable id + upsert file đổi. Đủ Pareto “không rebuild cả kho”.

**Trade-off:** id theo file vs theo chunk path — chọn một scheme và giữ ổn định giữa các lần chạy.

---

## F. Demo vs Production

| | Session C4 (demo) | Production |
|---|---|---|
| **Build** | Hash file + skip nếu trùng + upsert khi đổi | Object store events, delete orphan chunks, concurrent sync |
| **Fixture** | 1 file SOP sửa 1 đoạn | Corpus lớn, partial failure |
| **Cấm** | Xóa collection mỗi lần “cho chắc” rồi gọi là versioning | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C4 | Học ở |
|---|---|
| Quyền xem chunk | **C7** |
| Đo retrieval sau đổi doc | **A11 / B3** |
| Nguồn SQL không phải file | **C5 / loader sau** |

**Overengineer — đừng làm ở C4:** Git LFS sync; event mesh; qty×price.

---

Đủ bức tranh → [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
