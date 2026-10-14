# C7 — PII Presidio + JWT ACL ⭐ · OVERVIEW

> Đọc file này **trước** khi mở `IMPLEMENTATION.md`. Không có code.
> Implementation: [`IMPLEMENTATION.md`](IMPLEMENTATION.md)
> Map: **Redact + ACL**. Trước: [`../C6/brief.md`](../C6/brief.md). Sau: [`../C8/brief.md`](../C8/brief.md).
> Bắt buộc đọc lại tinh thần [`../A8/brief.md`](../A8/brief.md).

## A. Big Picture

**Doanh nghiệp đang giải:** (1) Một số tài liệu **cần nằm trong kho** nhưng phải **che PII** trước embed. (2) Nhân viên khác phòng không được retrieve chunk nội bộ. A8 chỉ **skip** — chưa đủ.

**C7 nằm đâu:** trên nền API (C1) + metadata (A9) + Presidio analyze đã biết (A8). Sau route C6. Trước resilience (C8).

```
Text
  → A8 policy: có thể vẫn block một số loại
  → ★ C7: Anonymizer redact → embed bản đã che
Query
  → ★ HTTPBearer + JWT
  → filter metadata vòng Chroma + kiểm ứng dụng (2 vòng)
```

**Nếu không có C7:** hoặc mất tài liệu (chỉ block), hoặc lộ PII / lộ chunk sai quyền.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước C7** | A8: detect → skip embed bot. C1: API không auth. Metadata A9 chưa đủ ACL. |
| **Vấn đề** | Cần giữ nội dung hữu ích đã che; cần phân quyền retrieve. |
| **C7 thêm** | `AnonymizerEngine` trước embed; JWT (`HTTPBearer` + pyjwt); **filter metadata 2 vòng**. |
| **Sau C7** | Redact + ACL demo. Chưa compliance pháp lý đủ; chưa HITL (D5). |

```
A8: PII? → skip index bot
C7: PII? → redact → index bản che + ACL lúc đọc
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải C7 |
|---|---|---|---|
| Ingest | Text + analyzer results | Anonymize → text che | Không tự viết NER lớn |
| Gắn meta | tenant, department_allowed, security_level, pii_redacted… | Vòng 1 lúc ghi | — |
| Query | Header Authorization Bearer | Decode JWT → claims | OAuth provider đầy đủ |
| Retrieve | Filter theo claims | Vòng 2 lúc đọc (+ kiểm app) | Tin mỗi mình Chroma filter |

**A8 vs C7 — nhớ cứng**

| | A8 | C7 |
|---|---|---|
| Hành động PII | **Block** embed bot | **Redact** rồi có thể embed |
| Auth | Không | JWT + ACL |

---

## D. Connection Map

| Liên hệ | Vì sao dính C7 |
|---|---|
| **A8** | Analyze nền; C7 thêm Anonymizer + chính sách “che thay vì chỉ chặn”. |
| **A9** | Metadata mở rộng field ACL; quality vẫn riêng. |
| **C1** | Gắn `HTTPBearer` trên route. |
| **C5/C6** | Kết quả SQL cũng có PII — cùng tư duy quyền (demo tối thiểu). |
| **D6** | Prompt injection / guardrail — không thay ACL. |

---

## E. Production Reality

**Phổ biến:** DLP + redact/quarantine; IdP JWT; ABAC/RBAC; audit; defense in depth (DB RLS + app filter).

**C7 mức tối thiểu:** redact trước embed + Bearer JWT + filter 2 vòng. Đủ Pareto bảo mật demo.

**Trade-off:** redact mạnh → mất ngữ cảnh; filter lỏng → lộ. Policy demo ghi rõ entity nào che.

---

## F. Demo vs Production

| | Session C7 (demo) | Production |
|---|---|---|
| **Build** | Presidio anonymize + pyjwt + metadata filter | IdP, key rotation, RLS, pen-test |
| **Token** | Ký HS256 local secret | RS256 / JWKS |
| **Cấm** | Coi “đã redact” = compliance xong; bỏ vòng filter thứ 2 | — |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có C7 | Học ở |
|---|---|
| Trace/audit request | **C8** |
| Duyệt case xám | **D5** |
| Session eval lộ PII | **D6 / A11** |

**Overengineer — đừng làm ở C7:** Keycloak full; tự train NER; qty×price.

---

Đủ bức tranh → phân biệt A8/C7 rồi [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
