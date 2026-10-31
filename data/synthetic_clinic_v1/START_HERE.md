# Clinic mô phỏng V1 - bắt đầu ở đây

Đây là **dữ liệu hoàn toàn giả** để học thiết kế một PII Processing Layer trong môi trường doanh nghiệp. Tên, số điện thoại, email và mã hồ sơ chỉ là fixture. Không dùng để liên hệ người thật, cung cấp dịch vụ y tế hoặc khẳng định tuân thủ pháp luật.

## Bài toán

Clinic có hai chi nhánh (`clinic-hcm`, `clinic-dn`), bot tư vấn công khai và hệ thống hồ sơ nội bộ. Giá Laser thay đổi theo ngày hiệu lực. Một số tài liệu có cùng thông tin nhưng quyền truy cập khác nhau. Hệ thống cần hiểu nguồn, phát hiện PII, kiểm tra bằng chứng, quyết định xử lý, bảo vệ dữ liệu trước khi index và kiểm quyền khi truy vấn.

## Cấu trúc

| Nơi | Vai trò |
|---|---|
| `source_of_truth.json` | Dữ liệu gốc sinh ra các tài liệu mới; **không phải đầu vào cho detector** |
| `documents/` | 15 tài liệu mới thuộc 7 định dạng: PDF, DOCX, XLSX, CSV, HTML, EML và TXT |
| `manifest.json` | Phân loại và đường dẫn 15 tài liệu mới + 8 fixture cũ được tái dùng |
| `answer_key/` | Nhãn gold; **đừng mở trước khi tự làm bài kiểm tra** |
| `tick10_holdout_do_not_open_yet/` | Tình huống mới đã tạo sẵn cho capstone; chỉ mở ở Tick 10 |
| `LEARNING_PATH.md` | Cách dùng corpus theo 10 Tick |

Corpus này **không thay** `ROADMAP_V2.md` và không tự cấp credit cho Tick nào. Các fixture cũ vẫn ở nguyên chỗ; manifest chỉ tham chiếu đến chúng. Fixture cũ thuộc các câu chuyện độc lập nên không dùng để suy ra số liệu, giá hoặc ID của ca mới.

## Bắt đầu Tick 01

1. Đọc `documents/01_bang_gia_hien_hanh.pdf`, `05_phieu_tiep_nhan_hcm.pdf`, `07_hoa_don_hcm.pdf` và `15_ghi_chu_chuyen_ca.txt`.
2. Tự lập bảng: trường nào là PII trực tiếp, gián tiếp, dữ liệu nghiệp vụ, secret hoặc không phải PII? Trường nào mơ hồ?
3. Giải thích tài liệu nào có thể vào bot công khai và vì sao. Chưa cần viết code.
4. Sau khi làm, mới đối chiếu nhãn trong `answer_key/` với mentor. Một nhãn đơn lẻ không thay thế được giải thích về nguồn và mục đích sử dụng.

## Quy tắc đánh giá

Mỗi Tick cần bằng chứng riêng: hiểu vấn đề, chọn giải pháp, thực hiện đúng phần cần code, kiểm thử, giải thích sai số và giới hạn. `PASS` của một file ingest không đồng nghĩa tài liệu an toàn để index. Không dùng dữ liệu gốc/answer key làm đầu vào cho hệ thống đang được đánh giá.
