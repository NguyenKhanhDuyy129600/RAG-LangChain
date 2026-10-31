# RAG Clinic — P2 Brief: PII Handling trong Ingestion (Rev.2 - Full)

## 1. Mục tiêu

Xây dựng lớp xử lý PII trong ingestion để:

- Phát hiện dữ liệu có khả năng là PII.
- Giảm nhận nhầm dữ liệu hợp lệ.
- Quyết định giữ, che, chuyển người duyệt hoặc chặn.
- Kiểm chứng thay đổi bằng test có nhãn.
- Giải thích được vì sao hệ thống chọn hành động đó.

P2 không phải bài học thuộc lòng Presidio. Mục tiêu là hiểu nguyên lý, chẩn đoán đúng vấn đề và chọn cách xử lý phù hợp.

## 2. Nguyên tắc cốt lõi & Production Reality

Recognizer phát hiện candidate; score là tín hiệu; validation kiểm tra bằng chứng; policy quyết định hành động; evaluation kiểm chứng chất lượng.

Không đồng nhất:

- Candidate được phát hiện với PII đã được xác minh.
- Score với xác suất candidate đúng.
- Phát hiện PII với quyết định chặn tài liệu.
- Một lần chạy thành công với production-ready.

Nguyên tắc kỹ thuật: Dùng giải pháp đơn giản nhất đáp ứng yêu cầu; chỉ thêm độ phức tạp khi có bằng chứng cho thấy cần thiết.

### ⚠️ PRODUCTION REALITY vs P2 SCOPE

Để mày thấy rõ "mức độ mình đang làm được bao nhiêu %", đây là bảng đối chiếu giữa Hệ thống PII Production (Ngân hàng/Y tế) và Scope của P2:

| Yếu tố Validation | Production Reality (8 yếu tố) | P2 Scope (Chỉ làm 3) | Gap (Cần làm sau) |
|---|---|---|---|
| 1. Format/Structure | Regex, độ dài, prefix | ✅ Sẽ làm | — |
| 2. Context | Keyword trước/sau | ✅ Sẽ làm | — |
| 3. Allowlist/Whitelist | Nguồn đáng tin cậy | ✅ Sẽ làm (set cứng) | Động từ DB |
| 4. Recognizer Evidence | Score, tên recognizer | ✅ Đọc để debug | — |
| 5. Checksum/Algorithm | Luhn, IBAN, CCCD checksum | ❌ Defer | Cần cho thẻ tín dụng |
| 6. Metadata/Provenance | File nội bộ vs công khai | ❌ Defer | Cần cho policy động |
| 7. Business Rules | Cross-field (VD: VIP → giữ SĐT) | ❌ Defer | Cần domain Clinic |
| 8. Organization Policy | Nghị định 13/2023, GDPR | ❌ Defer | Cần legal review |

Kết luận: P2 của mày đang làm ~40% Production Reality (3-4/8 yếu tố). Phần còn lại là gap có chủ đích, không phải bug.

## 3. Lộ trình học (Chi tiết từng bước + Production Gap)

### P2.0 — EXTRACT

**Cần hiểu:** PII được phân tích trên text đã trích xuất/OCR; chất lượng extraction ảnh hưởng đến phát hiện; metadata như file/trang/nguồn hỗ trợ truy vết.

**Không làm:** Không xây lại toàn bộ PDF/OCR nếu không liên quan đến lỗi PII đang kiểm thử.

⚠️ **Production Gap:** Production cần metadata provenance (file nào, trang nào) để điều chỉnh policy. P2 dùng text từ A7, không truyền metadata.

### P2.1 — DETECT (đang học)

**Cần hiểu:**

- `AnalyzerEngine` điều phối các recognizer đã đăng ký; registry cho biết engine thực sự sử dụng gì.
- Recognizer khác nhau có logic nhận diện và cách tạo score khác nhau.
- Kết quả thường có `entity_type`, `start`, `end`, `score` và metadata.
- Score không phải xác suất, cũng không mặc định so sánh trực tiếp được giữa mọi recognizer.
- `language` dùng cho phân tích NLP khác với `supported_regions` của `PhoneRecognizer`.
- `entities` có thể giới hạn loại entity được phân tích.
- `return_decision_process=True` hỗ trợ truy vết lý do nhận diện.
- Threshold lọc kết quả; không nên dùng nó để che lỗi cấu hình hoặc logic.

**Cách xử lý:**

- Kiểm tra cấu hình và recognizer thực sự đang chạy.
- Xác định recognizer tạo candidate và lý do.
- Kiểm tra score như một tín hiệu, không coi là kết luận.
- Chỉ thêm custom recognizer khi baseline thiếu khả năng nhận diện cần thiết.
- Kiểm tra thay đổi bằng test set.

**Quyết định hiện tại:**

- Giữ base score mặc định của recognizer có sẵn làm baseline.
- Với dữ liệu Việt Nam, kiểm tra `PhoneRecognizer(supported_regions=["VN"])`.
- Không sửa score toàn cục chỉ để khắc phục một false positive.
- Chỉ cấu hình score cho custom pattern khi có lý do và sẽ kiểm thử.

⚠️ **Production Gap:** Production cần custom NER (PhoBERT) cho Tên/Địa chỉ VN. P2 chưa làm, chỉ dùng `PhoneRecognizer` + `PatternRecognizer`.

### P2.2 — VALIDATE (Trọng tâm)

**Câu hỏi:** Candidate có đủ bằng chứng để được xem là loại dữ liệu đã nhận diện không?

**Học cách kiểm tra:**

- Cấu trúc/định dạng.
- Ngữ cảnh văn bản.
- Bằng chứng mạnh/yếu và giới hạn của rule.

**Case trọng tâm:**

- `350.000 VNĐ`: giá tiền có thể bị nhận nhầm thành số điện thoại.
- `0901234567`: số di động Việt Nam.
- `lan.nguyen.demo@gmail.com`: email.
- `1800.0000`: có thể là hotline công khai.

Không dùng một từ khóa như "Hotline" làm bằng chứng duy nhất để cho phép giữ dữ liệu. Allowlist phải dựa trên nguồn đáng tin cậy và policy rõ ràng.

⚠️ **Production Gap:**

- P2 chỉ dùng 3 yếu tố: Format, Context, Allowlist.
- Defer: Checksum (Luhn cho thẻ), Metadata (provenance), Business Rules (VIP logic).
- Hệ quả: Nếu gặp thẻ tín dụng thật, P2 sẽ không validate được checksum → có thể FP/FN.

### P2.3 — DECIDE

**Câu hỏi:** Dựa trên kết quả và policy, hệ thống cần làm gì?

**Các hành động:**

- **KEEP:** giữ khi policy cho phép.
- **REDACT:** che hoặc loại PII trước khi lưu/index.
- **REVIEW:** chuyển người có trách nhiệm kiểm tra.
- **BLOCK:** chặn khi rủi ro/policy yêu cầu.

Decision phụ thuộc loại dữ liệu, độ nhạy cảm, nguồn và yêu cầu nghiệp vụ. Không phải mọi candidate đều cần chặn toàn bộ tài liệu.

⚠️ **Production Gap:** Production cần workflow (email cho reviewer, SLA timeout), audit log immutable. P2 chỉ in ra console/file, không có UI review.

### P2.4 — VERIFY

**Câu hỏi:** Sau xử lý, PII có còn rò rỉ trong đầu ra không?

**Học cách:**

- Kiểm tra nội dung sau redaction.
- Kiểm tra dữ liệu thực sự được đưa vào lưu/index.
- Ghi log truy vết tối thiểu cần thiết.
- Tránh ghi PII nguyên văn vào log khi không cần.

⚠️ **Production Gap:** Production cần verify cả vector DB, metadata, log, trace. P2 chỉ verify markdown output (file wr_md).

### P2.5 — EVALUATION

**Câu hỏi:** Thay đổi có thực sự làm hệ thống tốt hơn không?

**Học:**

- Golden test set có nhãn.
- False positive: dữ liệu hợp lệ bị nhận nhầm là PII.
- False negative: PII bị bỏ sót.
- Precision, recall ở mức cần thiết.
- Regression test để sửa một case không làm hỏng case khác.

Không tuyên bố cải thiện chỉ vì một file PASS; cần kiểm tra các case đại diện liên quan.

⚠️ **Production Gap:** Production dùng CI/CD, hàng ngàn mẫu, tracking metric theo thời gian. P2 chỉ test 3 file fixtures thủ công.

## 4. Bộ fixture hiện tại (Giữ nguyên)

(Thư mục: `data/raw-intergration/`)

- `A10_Fixture_7_Trang.pdf`: PDF nhiều trang.
- `clinic_bang_gia_co_vien.pdf`: Bảng giá; kiểm tra false positive như 350.000.
- `clinic_bang_gia_js.html`: HTML chưa được hỗ trợ.
- `clinic_digital_simple.pdf`: PDF số, có hotline 1800.0000.
- `clinic_phieu_khach_co_pii.pdf`: Phiếu khách hàng giả lập.
- `clinic_scan_mo.pdf`: PDF scan/mờ.
- `corrupted_clinic.pdf`: PDF hỏng.
- `empty_header_clinic.pdf`: PDF không hợp lệ.

**Kết quả từng ghi nhận:**

- `350.000` bị `PhoneRecognizer` nhận diện thành `PHONE_NUMBER`, score 0.4, vùng DE.
- Cấu hình VN phù hợp hơn với dữ liệu tiếng Việt.
- Email và SĐT trong phiếu khách hàng được phát hiện; file bị SKIP.
- Hotline `1800.0000` được nhận diện là SĐT nhưng file PDF đơn giản vẫn PASS.

**Trạng thái thận trọng:** DETECT đã PASS một phần, cần xác nhận log batch cuối cùng.

## 5. Cách phân loại vấn đề trước khi sửa (Giữ nguyên)

- Sai cấu hình? → Sửa configuration.
- Thiếu khả năng nhận diện? → Bổ sung recognizer.
- Candidate có rồi nhưng thiếu bằng chứng? → Validation.
- Đã biết loại dữ liệu nhưng chưa biết được phép giữ không? → Decision policy.
- Không biết sửa có tốt hơn không? → Evaluation bằng test set.
- PII vẫn còn sau xử lý? → Verify đường đi dữ liệu/redaction.

## 6. Definition of Done (Update với yêu cầu Gap Report)

P2 chỉ hoàn thành khi:

- □ Cấu hình phù hợp và xác nhận engine batch thực sự dùng cấu hình đó.
- □ Fixture có kết quả mong đợi rõ ràng cho các case chính.
- □ Giá tiền không bị chặn nhầm chỉ vì trông giống số điện thoại.
- □ PII trong phiếu khách hàng được phát hiện và xử lý theo policy.
- □ Hotline chỉ được giữ khi policy/nguồn xác nhận được phép.
- □ Có hành động rõ ràng cho KEEP, REDACT, REVIEW và BLOCK.
- □ Đầu ra sau xử lý được kiểm tra để tránh PII lọt vào index.
- □ Có regression test cho các case đã sửa.
- □ Giải thích được lý do chọn giải pháp, giới hạn và trade-off.
- □ MỚI: Có file `decision.md` ghi rõ 5 yếu tố Production đã Defer (Checksum, Metadata, Business Rules, Policy, NER) và rủi ro tương ứng.

## 7. Guardrails — Chưa làm nếu chưa có lý do (Giữ nguyên)

- Không nâng threshold toàn cục để che false positive.
- Không bỏ qua tất cả số điện thoại.
- Không allowlist chỉ dựa trên từ "Hotline".
- Không xây framework PII phức tạp khi vài rule rõ ràng đã đủ.
- Không thêm recognizer chỉ vì có thể thêm.
- Không đào sâu tính năng Presidio không liên quan đến case hiện tại.

## 8. Điểm dừng và bước tiếp theo (Update)

**Điểm hiện tại:** P2.1 — DETECT; chuyển sang P2.2 — VALIDATE sau khi xác nhận cấu hình và batch log.

**Việc tiếp theo:**

- Xác nhận `PhoneRecognizer` dùng `supported_regions=["VN"]`.
- Chạy lại 3 file: `clinic_bang_gia_co_vien.pdf`, `clinic_phieu_khach_co_pii.pdf`, `clinic_digital_simple.pdf`.
- Lưu kết quả mong đợi và thực tế.
- Xây validation cho FP 350.000 với 3 yếu tố (Format, Context, Allowlist).
- Chỉ sau đó mới chuyển sang decision policy.

Nếu cuộc hội thoại bị lệch sang câu hỏi sâu, quay lại: Nó đang giúp hoàn thành layer nào trong P2, và có cần thiết cho fixture/Definition of Done hiện tại không? Nếu không, ghi lại để học sau.

## Tóm tắt

P2 dạy cách xây pipeline PII có thể giải thích và kiểm chứng: Detect → Validate → Decide → Verify → Evaluate. Configuration và custom recognizer là công cụ, không phải mục tiêu.

⚠️ **Lưu ý:** P2 chỉ làm ~40% Production Reality. 5 yếu tố còn lại (Checksum, Metadata, Business Rules, Policy, NER) là gap có chủ đích, phải ghi vào `decision.md`.
