# C7 — PII Presidio Anonymizer + JWT ACL ⭐

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: **Security** — redact trước embed + ACL lúc query.
> Trước: [`../C6/brief.md`](../C6/brief.md). Sau: [`../C8/brief.md`](../C8/brief.md).
> **A8 vs C7:** [`../A8/brief.md`](../A8/brief.md) = **chặn** vào index bot; C7 = **redact** + **JWT ACL** (filter metadata 2 vòng).

| File | Việc |
|---|---|
| [`OVERVIEW.md`](OVERVIEW.md) | Redact vs block; JWT; filter 2 vòng; liên hệ A8 |
| [`IMPLEMENTATION.md`](IMPLEMENTATION.md) | AnonymizerEngine; HTTPBearer+pyjwt; metadata filter; PROVE |

Fixture PII synthetic. Không qty×price.
