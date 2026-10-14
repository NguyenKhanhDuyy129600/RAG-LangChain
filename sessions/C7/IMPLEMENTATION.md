# C7 — PII Presidio + JWT ACL ⭐ · IMPLEMENTATION

> Chỉ mở sau [`OVERVIEW.md`](OVERVIEW.md). Liên hệ: [`../A8/brief.md`](../A8/brief.md).
> Lib: Presidio `AnonymizerEngine`; FastAPI `HTTPBearer`; `pyjwt`. Filter metadata 2 vòng.

## Mental model (kỹ thuật)

**Invariant:** (1) Trước embed: analyze → **anonymize** → index bản đã che + metadata ACL. (2) Lúc query: bắt Bearer → decode JWT → **filter retrieve theo claims** và kiểm lại ở lớp app (2 vòng).

```
ingest: text → Analyzer → Anonymizer → documents + meta(acl, pii_redacted=True)
query:  Authorization: Bearer <jwt>
          → claims {tenant_id, department, role/...}
          → Chroma where-filter
          → (vòng 2) lọc/verify kết quả trước trả client
```

## Capability status (C7)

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
| Text có SĐT nhưng SOP vẫn cần | Redact rồi embed | Chỉ dựa “bot đừng nói” |
| Tài liệu cấm mọi dạng vào bot | Giữ policy **A8 block** | Redact mọi thứ rồi mở hết |
| Request không token | 401 | Filter “all” mặc định |
| User sai phòng | Filter loại chunk | Tin LLM tự che |

Lib: `presidio_anonymizer.AnonymizerEngine`; `fastapi.security.HTTPBearer`; `jwt` (PyJWT).

---

## API (lib-call chuẩn)

```python
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()
results = analyzer.analyze(text=text, language="en")
redacted = anonymizer.anonymize(text=text, analyzer_results=results)
# redacted.text → đưa đi chunk/embed
```

```python
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

security = HTTPBearer()

def current_claims(creds: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    try:
        return jwt.decode(creds.credentials, SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid token")
```

Metadata filter (ý tưởng vòng 1 đã ghi lúc ingest — vòng 2 lúc query):

```python
# where = {
#   "$and": [
#     {"tenant_id": {"$eq": claims["tenant_id"]}},
#     {"department_allowed": {"$in": ["all", claims["department"]]}},
#   ]
# }
# rồi vẫn duyệt kết quả ở app — không bỏ vòng 2
```

- User viết: policy entity redact; gắn Depends vào `/query`; map claims → filter.

---

## Thứ tự làm (không dump solution)

| Bước | Làm gì | Input → output | Test chứng minh |
|---|---|---|---|
| 1 | `anonymize_text(text)` bọc analyze+anonymize | str → str che | SĐT synthetic không còn dạng số đầy đủ |
| 2 | Nối trước embed; meta `pii_redacted=True` + ACL fields | — | Chunk lưu bản che |
| 3 | Cấp JWT demo 2 role/phòng khác nhau | claims → token | Decode ra đúng field |
| 4 | `HTTPBearer` trên `/query` | no token → 401 | Có token → vào handler |
| 5 | Filter Chroma theo claims + lọc app lần 2 | query → docs | Token phòng A không thấy chunk chỉ phòng B |

---

## Deliverable

| | |
|---|---|
| **Code** | Redact pipeline + JWT dependency + filter 2 vòng. |
| **Ô vàng** | Embed không chứa PII thô (fixture); query phân quyền theo JWT. |
| **Không** | Thay A8 bằng cách bỏ block hoàn toàn không policy; OAuth IdP; qty×price. |

---

## PROVE (gợi ý)

1. Text PII → sau anonymize không còn entity thô trên bản embed (kiểm chuỗi).
2. Không Bearer → 401; Bearer đúng → 200.
3. Hai token khác department → tập chunk khác nhau; giải thích A8 block vs C7 redact+ACL.

## Tự kiểm

1. A8 và C7 khác nhau hành động PII thế nào?
2. Vì sao cần **hai** vòng filter?
3. `pii_redacted=True` chứng minh điều gì — và không chứng minh điều gì?
