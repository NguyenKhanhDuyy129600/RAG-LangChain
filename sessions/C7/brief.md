# C7 — VIETNAMESE PII REDACTION + JWT/ACL · BRIEF (OPTIMIZED)

> **Đích:** Hiểu và triển khai hai hàng rào tách biệt: **PII minimization trước embed** và **authorization trước khi dữ liệu rời hệ thống**.
> **Trước:** A8 (PII block), A9 metadata, C1 API, C5–C6 Postgres/SQL. **Sau:** C8 tracing và D6 security eval.
> **Mức học:** DEEP-DIVE theo chiều sâu kiểm chứng (false negatives/positives, token tampering, cross-tenant leakage). **Không pass theo giờ.**

## A. WHY LEARN — PRODUCTION REALITY

- A8: phát hiện PII → **skip** nội dung khỏi bot index theo policy. C7: có tài liệu vẫn phải giữ tri thức nhưng cần **redact** một số trường trước embed; một số tài liệu vẫn phải **block** hoàn toàn. Không biến `redact` thành quyền index mọi thứ.
- PII detection là bài toán sai sót hai chiều: **false negative** (lộ) và **false positive** (che nhầm dữ liệu hữu ích). Dữ liệu Việt Nam cần recognizer/cấu hình phù hợp; **không mặc định giả sử `analyze(language="vi")` chạy được** chỉ vì đã truyền mã ngôn ngữ.
- JWT là **authentication evidence**, không tự động là authorization. Department/tenant trong token phải được đối chiếu với chính sách quyền ở retriever, SQL và response.

## B. SAU C7 MÀY TỰ LÀM ĐƯỢC GÌ?

1. Phân biệt **detect / redact / quarantine / block** và thiết kế policy theo loại tài liệu.
2. Cấu hình Presidio `AnalyzerEngine`/registry hỗ trợ recognizer VN trên tập test synthetic; tùy bản cài đặt, cần khai báo supported language và xử lý NLP engine tương thích, **không đổi mỗi `language` tham số**.
3. Viết/test custom `PatternRecognizer` cho **SĐT VN** và **CCCD** với context/validation phù hợp, biết regex `\d{12}` dễ false positive. Mở rộng hộ chiếu hoặc PERSON chỉ khi fixture có nhu cầu.
4. `AnonymizerEngine` → nội dung được che **trước chunk/embed**, nhưng vẫn lưu metadata provenance/classification cần thiết (không nhét PII vào metadata).
5. Verify JWT: chữ ký, thuật toán cố định, `exp`, `iss`/`aud` theo cấu hình, claims hợp lệ. Phân biệt 401 (không xác thực) và 403 (không đủ quyền).
6. Lọc **tenant/department** ở cả bước retrieve trước LLM và bước app kiểm lần hai. Kết quả SQL từ C6 cũng phải qua permission policy; cache và trace không được bypass hoặc phát tán PII.
7. Đánh giá recognizer bằng **gold spans**: precision/recall hoặc TP, FP, FN trên cả positive/negative fixtures, phân tích case bỏ sót thay vì chỉ ghi “20 file pass”.

## C. CONNECTION MAP

```text
Ingest A0–A10 → classify sensitivity
    ├─ BLOCK / QUARANTINE (A8 policy) → không index bot
    └─ REDACT-ALLOWED → VN analyzer + anonymizer → clean safe text
                         → chunk/embed + provenance + ACL metadata

Query /v1/query → verify JWT + authorize
    ├─ Chroma: filter tenant/department → app verify again → context
    ├─ SQL C6: row-level policy/safe-view/parameterized tenant filter → rows
    └─ cache: partition theo tenant/permission + version → safe hit/miss
                 ↓
             LLM answer → output policy check (khi cần)
```

**Invariant:** Không có quyền thì **không được lấy context**. Không dựa vào system prompt để che dữ liệu đã retrieve sai quyền.

## D. MINIMUM TECHNICAL CORE

| Thành phần | Hiểu sâu cái gì? | Rủi ro cần nhớ |
|---|---|---|
| Recognizer | Pattern, context, supported language, kiểm thử bằng gold spans | Pattern quá rộng làm che sai; pattern thiếu gây lọt |
| PII policy | `block` khác `redact` | Che số rồi vẫn lộ qua metadata/log |
| Redaction | Entity span → anonymized text, gắn provenance | Thấy `pii_redacted=True` không có nghĩa sạch 100% |
| JWT | Signature / expiry / issuer / audience / fixed alg | Claims do user gửi thẳng không có giá trị |
| ACL | Filter trước retrieval + verify trước LLM/client | Client fake doc_id / cross-tenant |
| SQL authorization | C6 SELECT-only khác C7 row/tenant permission | Read-only SQL vẫn leak dữ liệu |

*Demo học — API mang tính định hướng, phải đối chiếu package version:*

```python
# Không phải: analyzer = AnalyzerEngine(); analyzer.analyze(..., language="vi") rồi tự tin pass.
# Phải cấu hình registry recognizer VN + language support / NLP engine thích hợp,
# sau đó test detect trên gold spans → anonymizer.anonymize(...).

# jwt.decode(token, KEY, algorithms=["HS256"], audience=AUD, issuer=ISS)
# principal = validate_claims(...)
# context = retrieve_with_acl(principal, question)
```

Chọn regex số CCCD theo format cùng ngữ cảnh “CCCD/căn cước”, ranh giới ký tự và các quy tắc có căn cứ. Dữ liệu giả có thể dùng số 12 chữ số bất kỳ **để kiểm thử regex**, nhưng không được xem mọi số 12 chữ số là CCCD thật.

## E. BUILD — THỨ TỰ TRIỂN KHAI

| Bước | Việc cần làm | PROVE |
|---|---|---|
| 1 | Tạo fixture synthetic gồm PII và non-PII (ví dụ 20 đoạn dương tính + 20 đoạn âm tính) | Có nhãn gold spans, không dùng dữ liệu bệnh nhân thật |
| 2 | Chạy baseline Presidio theo cấu hình hiện có, ghi nhận khả năng hỗ trợ VN | Báo cáo **thực đo**, không tuyên bố EN luôn `[]` |
| 3 | Thêm VN phone + CCCD recognizer, chạy lại gold | Bảng TP/FP/FN; soi ít nhất 3 lỗi đặc trưng |
| 4 | Gắn policy block/redact; nối vào trước embedding; kiểm Chroma sau ingest | Không còn entity nhạy theo **test cases đã định nghĩa**; file phải block thì không có chunk |
| 5 | Bổ sung ACL metadata theo tenant/department ở ingest | Metadata ở những chunk có thật, không lộ raw PII |
| 6 | Bảo vệ `/v1/query` bằng JWT dependency; thử expired/modified/wrong signature | 401 hoặc 403 đúng ngữ nghĩa |
| 7 | Filter 2 vòng ở vector; bảo vệ SQL path khỏi cross-tenant | Token A không thấy document/row của B |
| 8 | Kiểm cache, citations, streaming, logs không lộ nội dung trái quyền | Không có leakage qua nhánh phụ |

## F. FAILURE / ADVERSARIAL TESTS

- Positive SĐT dạng `0912345678`, `+84912345678`; negative chuỗi số giá, mã dịch vụ, hóa đơn → đo cả FN và FP.
- CCCD đứng cạnh từ “CCCD”, chuỗi 12 số đứng riêng không có ngữ cảnh, mã hóa đơn 12 số: so false positive.
- Token: thiếu, giả mạo, hết hạn, sai signature, sai issuer/audience, claim thiếu → fail closed.
- Phòng A truy vấn tài liệu B hoặc SQL rows B, gửi `doc_id` giả, cache key trùng nội dung → đều không được trả dữ liệu không có quyền.
- PII đã che ở page content nhưng còn trong `metadata`, tracing prompt hoặc logs → phải phát hiện và sửa.

**Metric demo:** báo TP/FP/FN trên tập đã gắn nhãn; có thể đặt mục tiêu FN=0 trên các pattern synthetic đã hỗ trợ, nhưng **không tuyên bố FN=0 ngoài đời**. Nếu test fail thì ghi gap + policy quarantine thay vì đánh dấu hoàn thành giả.

## G. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

**Trước:** A8 chủ yếu skip, API không đủ ACL. **Sau:** tài liệu có thể giữ bản che theo policy; `/v1/query` xác thực, filter quyền ở vector và SQL; truy cập trái quyền không cung cấp context.

**Definition of Done:** 1 tài liệu block + 1 redact + 1 negative sample; test JWT 401/403; 2 user synthetic A/B hỏi cùng câu nhưng chỉ thấy dữ liệu của mình; scan logs/metadata; báo cáo FP/FN có gold; gọi HTTP thật qua C1, không chỉ mock một hàm.

## H. WHAT NOT TO BUILD / BUILD LATER

Không tự train PhoBERT NER, không tự làm OAuth IdP/JWKS, không tuyên bố GDPR/PDPA compliance đầy đủ. Production cần threat modeling, key rotation, audit, row-level security, chính sách giữ/xóa PII, privacy review; không coi demo C7 là giấy bảo đảm pháp lý.

## I. PRODUCTION ANSWER — TỰ KIỂM

1. Vì sao Presidio dùng `language="vi"` chưa chắc đã nhận diện tiếng Việt?
2. Làm sao phân biệt `FP` và `FN`? Vì sao tập toàn positive không đo được FP đủ tốt?
3. Khác nhau giữa 401 và 403? Read-only account có giúp ngăn đọc nhầm phòng không?
4. A8 block hay C7 redact: mày chọn dựa trên policy nào?
5. Vì sao metadata `pii_redacted=True` **không bảo đảm** hết PII?
