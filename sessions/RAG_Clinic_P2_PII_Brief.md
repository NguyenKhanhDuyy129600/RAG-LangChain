# RAG Clinic --- P2 Brief: PII Handling trong Ingestion

## 1. Mục tiêu

Xây dựng lớp xử lý PII trong ingestion để: - Phát hiện dữ liệu có khả
năng là PII. - Giảm nhận nhầm dữ liệu hợp lệ. - Quyết định giữ, che,
chuyển người duyệt hoặc chặn. - Kiểm chứng thay đổi bằng test có nhãn. -
Giải thích được vì sao hệ thống chọn hành động đó.

**P2 không phải bài học thuộc lòng Presidio.** Mục tiêu là hiểu nguyên
lý, chẩn đoán đúng vấn đề và chọn cách xử lý phù hợp.

## 2. Nguyên tắc cốt lõi

> Recognizer phát hiện candidate; score là tín hiệu; validation kiểm tra
> bằng chứng; policy quyết định hành động; evaluation kiểm chứng chất
> lượng.

Không đồng nhất: - Candidate được phát hiện với PII đã được xác minh. -
Score với xác suất candidate đúng. - Phát hiện PII với quyết định chặn
tài liệu. - Một lần chạy thành công với production-ready.

Nguyên tắc kỹ thuật: **Dùng giải pháp đơn giản nhất đáp ứng yêu cầu; chỉ
thêm độ phức tạp khi có bằng chứng cho thấy cần thiết.**

## 3. Lộ trình học

### P2.0 --- EXTRACT

**Cần hiểu:** PII được phân tích trên text đã trích xuất/OCR; chất lượng
extraction ảnh hưởng đến phát hiện; metadata như file/trang/nguồn hỗ trợ
truy vết.

**Không làm:** Không xây lại toàn bộ PDF/OCR nếu không liên quan đến lỗi
PII đang kiểm thử.

### P2.1 --- DETECT (đang học)

**Cần hiểu:** - `AnalyzerEngine` điều phối các recognizer đã đăng ký;
registry cho biết engine thực sự sử dụng gì. - Recognizer khác nhau có
logic nhận diện và cách tạo score khác nhau. - Kết quả thường có
`entity_type`, `start`, `end`, `score` và metadata. - Score không phải
xác suất, cũng không mặc định so sánh trực tiếp được giữa mọi
recognizer. - `language` dùng cho phân tích NLP khác với
`supported_regions` của `PhoneRecognizer`. - `entities` có thể giới hạn
loại entity được phân tích. - `return_decision_process=True` hỗ trợ truy
vết lý do nhận diện. - Threshold lọc kết quả; không nên dùng nó để che
lỗi cấu hình hoặc logic.

**Cách xử lý:** 1. Kiểm tra cấu hình và recognizer thực sự đang chạy. 2.
Xác định recognizer tạo candidate và lý do. 3. Kiểm tra score như một
tín hiệu, không coi là kết luận. 4. Chỉ thêm custom recognizer khi
baseline thiếu khả năng nhận diện cần thiết. 5. Kiểm tra thay đổi bằng
test set.

**Quyết định hiện tại:** - Giữ base score mặc định của recognizer có sẵn
làm baseline. - Với dữ liệu Việt Nam, kiểm tra
`PhoneRecognizer(supported_regions=["VN"])`. - Không sửa score toàn cục
chỉ để khắc phục một false positive. - Chỉ cấu hình score cho custom
pattern khi có lý do và sẽ kiểm thử.

### P2.2 --- VALIDATE

**Câu hỏi:** Candidate có đủ bằng chứng để được xem là loại dữ liệu đã
nhận diện không?

Học cách kiểm tra: - Cấu trúc/định dạng. - Ngữ cảnh văn bản. - Bằng
chứng mạnh/yếu và giới hạn của rule.

Case trọng tâm: - `350.000 VNĐ`: giá tiền có thể bị nhận nhầm thành số
điện thoại. - `0901234567`: số di động Việt Nam. -
`lan.nguyen.demo@gmail.com`: email. - `1800.0000`: có thể là hotline
công khai.

Không dùng một từ khóa như "Hotline" làm bằng chứng duy nhất để cho phép
giữ dữ liệu. Allowlist phải dựa trên nguồn đáng tin cậy và policy rõ
ràng.

### P2.3 --- DECIDE

**Câu hỏi:** Dựa trên kết quả và policy, hệ thống cần làm gì?

Các hành động: - `KEEP`: giữ khi policy cho phép. - `REDACT`: che hoặc
loại PII trước khi lưu/index. - `REVIEW`: chuyển người có trách nhiệm
kiểm tra. - `BLOCK`: chặn khi rủi ro/policy yêu cầu.

Decision phụ thuộc loại dữ liệu, độ nhạy cảm, nguồn và yêu cầu nghiệp
vụ. Không phải mọi candidate đều cần chặn toàn bộ tài liệu.

### P2.4 --- VERIFY

**Câu hỏi:** Sau xử lý, PII có còn rò rỉ trong đầu ra không?

Học cách: - Kiểm tra nội dung sau redaction. - Kiểm tra dữ liệu thực sự
được đưa vào lưu/index. - Ghi log truy vết tối thiểu cần thiết. - Tránh
ghi PII nguyên văn vào log khi không cần.

### P2.5 --- EVALUATION

**Câu hỏi:** Thay đổi có thực sự làm hệ thống tốt hơn không?

Học: - Golden test set có nhãn. - False positive: dữ liệu hợp lệ bị nhận
nhầm là PII. - False negative: PII bị bỏ sót. - Precision, recall ở mức
cần thiết. - Regression test để sửa một case không làm hỏng case khác.

Không tuyên bố cải thiện chỉ vì một file PASS; cần kiểm tra các case đại
diện liên quan.

## 4. Bộ fixture hiện tại

Thư mục: `data/raw-intergration/`

  -----------------------------------------------------------------------
  Fixture                             Mục đích
  ----------------------------------- -----------------------------------
  `A10_Fixture_7_Trang.pdf`           PDF nhiều trang

  `clinic_bang_gia_co_vien.pdf`       Bảng giá; kiểm tra false positive
                                      như `350.000`

  `clinic_bang_gia_js.html`           HTML chưa được hỗ trợ trong
                                      dispatcher hiện tại

  `clinic_digital_simple.pdf`         PDF số, có hotline `1800.0000`

  `clinic_phieu_khach_co_pii.pdf`     Phiếu khách hàng giả lập có email
                                      và số điện thoại

  `clinic_scan_mo.pdf`                PDF scan/mờ, kiểm tra OCR

  `corrupted_clinic.pdf`              PDF hỏng

  `empty_header_clinic.pdf`           PDF không hợp lệ/thiếu cấu trúc
  -----------------------------------------------------------------------

Kết quả từng ghi nhận: - `350.000` bị `PhoneRecognizer` nhận diện thành
`PHONE_NUMBER`, score `0.4`, theo vùng `DE`. - Thử nghiệm độc lập cho
thấy cấu hình `VN` phù hợp hơn với dữ liệu tiếng Việt ở một số case. -
Email và số điện thoại trong phiếu khách hàng được phát hiện; file bị
SKIP theo logic hiện có. - Hotline `1800.0000` được nhận diện là số điện
thoại nhưng file PDF đơn giản vẫn PASS trong một lần chạy. - Một batch
trước đó vẫn SKIP bảng giá vì `350.000`; cần xác nhận log batch sau khi
cấu hình engine thực tế được cập nhật.

**Trạng thái thận trọng:** DETECT đã được đánh dấu PASS trong phiên học,
nhưng cần xác nhận log batch cuối cùng cho bảng giá. Chưa xem toàn bộ P2
là PASS.

## 5. Cách phân loại vấn đề trước khi sửa

1.  **Sai cấu hình?** → Sửa configuration.
2.  **Thiếu khả năng nhận diện?** → Cân nhắc bổ sung recognizer.
3.  **Candidate có rồi nhưng thiếu bằng chứng?** → Validation.
4.  **Đã biết loại dữ liệu nhưng chưa biết được phép giữ không?** →
    Decision policy.
5.  **Không biết sửa có tốt hơn không?** → Evaluation bằng test set.
6.  **PII vẫn còn sau xử lý?** → Verify đường đi dữ liệu/redaction.

Không viết custom code trước khi xác định vấn đề thuộc nhóm nào.

## 6. Definition of Done

P2 chỉ hoàn thành khi: - \[ \] Cấu hình phù hợp và xác nhận engine batch
thực sự dùng cấu hình đó. - \[ \] Fixture có kết quả mong đợi rõ ràng
cho các case chính. - \[ \] Giá tiền không bị chặn nhầm chỉ vì trông
giống số điện thoại. - \[ \] PII trong phiếu khách hàng được phát hiện
và xử lý theo policy. - \[ \] Hotline chỉ được giữ khi policy/nguồn xác
nhận được phép. - \[ \] Có hành động rõ ràng cho KEEP, REDACT, REVIEW và
BLOCK trong phạm vi dự án. - \[ \] Đầu ra sau xử lý được kiểm tra để
tránh PII lọt vào index. - \[ \] Có regression test cho các case đã
sửa. - \[ \] Giải thích được lý do chọn giải pháp, giới hạn và
trade-off.

Đây là tiêu chí cho phạm vi portfolio, không phải chứng nhận bảo mật hay
cam kết đáp ứng mọi yêu cầu production.

## 7. Guardrails --- Chưa làm nếu chưa có lý do

-   Không nâng threshold toàn cục để che false positive.
-   Không bỏ qua tất cả số điện thoại.
-   Không allowlist chỉ dựa trên từ "Hotline".
-   Không xây framework PII phức tạp khi vài rule rõ ràng đã đủ.
-   Không thêm recognizer chỉ vì có thể thêm.
-   Không đào sâu tính năng Presidio không liên quan đến case hiện tại.

## 8. Điểm dừng và bước tiếp theo

**Điểm hiện tại:** P2.1 --- DETECT; chuyển sang P2.2 --- VALIDATE sau
khi xác nhận cấu hình và batch log.

**Việc tiếp theo:** 1. Xác nhận `PhoneRecognizer` trong đúng
`AnalyzerEngine` chạy batch dùng `supported_regions=["VN"]`. 2. Chạy lại
ít nhất `clinic_bang_gia_co_vien.pdf`, `clinic_phieu_khach_co_pii.pdf`
và `clinic_digital_simple.pdf`. 3. Lưu kết quả mong đợi và thực tế cho
từng case. 4. Xây validation cho false positive `350.000` mà không làm
bỏ sót số điện thoại thật. 5. Chỉ sau đó mới chuyển sang decision
policy.

Nếu cuộc hội thoại bị lệch sang câu hỏi sâu, quay lại: **Nó đang giúp
hoàn thành layer nào trong P2, và có cần thiết cho fixture/Definition of
Done hiện tại không?** Nếu không, ghi lại để học sau.

## Tóm tắt

**P2 dạy cách xây pipeline PII có thể giải thích và kiểm chứng: Detect →
Validate → Decide → Verify → Evaluate. Configuration và custom
recognizer là công cụ, không phải mục tiêu.**
