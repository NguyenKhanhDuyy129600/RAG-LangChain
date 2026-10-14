# C4 — Re-ingest & Versioning · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md).
> Nền metadata: [`../A9/brief.md`](../A9/brief.md). Không implement `qty×price`.
> Code dự kiến: hash util + registry hash + đường ingest dùng upsert.

## Mental model (kỹ thuật)

**Invariant:** Mỗi file có **id ổn định** và **sha256** nội dung. Hash trùng bản đã index → **không embed lại**. Hash đổi → chunk lại + **upsert** Chroma theo id (ghi đè bản cũ), không nhân bản mù.

```
path → read bytes → sha256
  → nếu hash == stored[path]: skip
  → else: chunk → ids ổn định → collection.upsert(...) → lưu hash mới
```

## Capability status (C4)

| | Hiện tại |
|---|---|
| **Concept Understood** | Chưa |
| **Implemented** | Chưa |
| **Tested** | Chưa |
| **Production-ready** | Chưa |

---

## Quyết định (user viết glue)

| Tình huống | Làm | Không làm |
|---|---|---|
| File chưa đổi | Skip embed | Upsert lại “cho chắc” tốn tiền |
| File đổi 1 đoạn | Re-chunk file đó + upsert | Drop toàn collection |
| Cần provenance | Giữ/kế thừa field A9 + thêm hash | Xóa metadata A9 |
| Đúng tiền hóa đơn | Auto Fill — **không** C4 | — |

Lib: `hashlib.sha256`; Chroma `upsert` (đúng client đang dùng — HttpClient sau C2).

---

## API (lib-call chuẩn)

```python
import hashlib

def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
```

```python
# Chroma — bề mặt (đúng object collection trong repo)
# collection.upsert(
#     ids=[...],          # ổn định theo source+unit/chunk index
#     documents=[...],
#     metadatas=[...],    # gồm hash / source / field A9 liên quan
# )
```

- **Vào:** path file. **Ra:** `skipped` | `upserted` + hash.
- User viết: scheme id ổn định; chỗ lưu hash (sqlite/json/meta); nhánh skip.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | `file_sha256` | path → hex | Cùng file → cùng hash; sửa 1 byte → hash đổi |
| 2 | Scheme id ổn định (vd source+chunk_i) | meta → id str | Hai lần chạy cùng file → cùng ids |
| 3 | Registry hash (file → hash đã index) | — | Đọc/ghi được |
| 4 | Nhánh ingest: so hash → skip hoặc upsert | path → status | Lần 1 upsert; lần 2 không đổi → skip |
| 5 | Sửa nội dung file demo → lần 3 upsert; query thấy nội dung mới | — | Không full rebuild các file khác |

---

## Deliverable

| | |
|---|---|
| **Code** | Hash + registry + upsert incremental trên đường ingest. |
| **Ô vàng** | File không đổi → skip; file đổi → cập nhật không xóa cả kho. |
| **Không** | qty×price; drop collection như “versioning”; JWT. |

---

## PROVE (gợi ý)

1. Ingest lần 2 cùng file → skip (log/status chứng minh).
2. Đổi nội dung → upsert; retrieval/query phản ánh bản mới (ít nhất 1 câu kiểm).
3. Nêu liên hệ: A9 metadata vs hash C4 — bổ sung, không thay quality gate.

## Tự kiểm

1. Vì sao id phải ổn định giữa các lần ingest?
2. Skip khi hash trùng tiết kiệm gì?
3. A9 `ingest_date` / provenance khác `sha256` thế nào?
