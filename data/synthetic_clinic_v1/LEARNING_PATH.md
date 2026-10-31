# Dùng corpus này xuyên suốt 10 Tick PII

| Tick | Quyết định cần học | Tài liệu trọng tâm | Bằng chứng cần tạo |
|---|---|---|---|
| 01 | Cái gì là PII, dữ liệu nhạy cảm, secret hoặc non-PII? | 01, 05, 07, 15 và `pii_cases.jsonl` sau khi tự phân loại | Bảng taxonomy và ca mơ hồ có lý do |
| 02 | Chọn pattern, NER, field metadata hay kết hợp? | 05, 08, 12, 15 | Ma trận chiến lược cùng FP/FN dự kiến |
| 03 | Khi nào cần recognizer mã riêng? | `BN-HCM-001`, mã đơn `0912345678` | Custom recognizer, positive/negative/edge tests |
| 04 | Format, numbering, existence, ownership khác nhau thế nào? | 04, 05, 08, 14 | Validation phone/email/patient ID; Test D và giới hạn rõ |
| 05 | Cùng chuỗi nhưng nguồn/field khác nhau? | 01, 03, 05, 13, 15 | Bằng chứng context/provenance; trường hợp REVIEW |
| 06 | Cho đích công khai hay nội bộ, hành động nào? | Toàn bộ `documents/` | Bảng policy KEEP/REDACT/REVIEW/BLOCK |
| 07 | Chặn hay che trước khi index? | 03, 05, 06, 07 | Payload trước/sau xử lý; kiểm page content và metadata |
| 08 | Ai được xem/khôi phục PII, tenant nào? | 04, 08, 10, 12 | Test hai user/two tenants, fail closed, audit tối thiểu |
| 09 | Hệ thống làm tốt đến đâu? | Corpus mới + 8 legacy challenge | Gold spans, TP/FP/FN, regression và error analysis |
| 10 | Giải ca Clinic mới không có hướng dẫn từng bước | `tick10_holdout_do_not_open_yet/` chỉ mở ở Tick 10 | Thiết kế, code, test, review trade-off |

**Đường học:** mở lại Tick 01 để đánh giá năng lực thật. Phần đã biết được chứng minh bằng ca mới và đi nhanh; phần thiếu học sâu. Tick 04 chưa được xem là hoàn tất. Không mở answer key trước khi tự thử.

**Ranh giới quan trọng:** phiếu bệnh nhân vẫn là tài liệu nội bộ dù số điện thoại đã được che. Bảng giá cũ có giá hợp lệ trong quá khứ nhưng không là nguồn giá hiện hành. Một mã có format hợp lệ không chứng minh nó tồn tại hoặc thuộc người đang khai báo.
