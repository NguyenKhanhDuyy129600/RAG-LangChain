<!-- page-0 -->

**CLINIC OPS / A10 TEST DOCUMENT** 

**TEXT / SOP** 

**Quy trình tiếp nhận mẫu** 

SOP-CLN-024  |  Ban hành: 12/09/2026  |  Phiên bản: 2.1 

# **1. Mục đích và phạm vi** 

Tài liệu mô tả quy trình xử lý hồ sơ tiếp nhận mẫu trong hệ thống phòng khám giả lập. Nhân viên tiếp nhận xác nhận mã đơn, chuẩn hóa thông tin loại mẫu và bàn giao đúng kênh trước khi xử lý. Tất cả tên, mã và dữ liệu trong tài liệu được tạo để phục vụ kiểm thử ingestion. 

# **2. Trình tự thao tác** 

## **Bước 01 - Kiểm tra hồ sơ** 

Đối chiếu mã đơn, thời điểm nhận và trạng thái niêm phong. Hồ sơ thiếu trường quan trọng phải được đánh dấu cần rà soát; không tự điền giá trị từ suy đoán. 

## **Bước 02 - Gán nhóm phân loại** 

Ghi nhóm mẫu, mục đích kiểm tra và mức ưu tiên. Không dùng tên file hoặc thứ tự trang để thay thế thông tin nghiệp vụ. 

## **Bước 03 - Tiếp nhận và lưu dấu vết** 

Lưu nhân viên xử lý, mốc thời gian và mã tham chiếu. Mỗi thay đổi phải có lý do để hỗ trợ việc đối soát. 

## **Bước 04 - Đánh giá chất lượng** 

Trang rõ và trích xuất đủ thông tin có thể đi luồng mặc định; trang hỏng, scan hoặc khó đọc cần phân luồng phù hợp. 

## **Nguyên tắc A10:** 

Một trang gặp lỗi không đồng nghĩa toàn bộ tài liệu phải thất bại. Mỗi trang có trạng thái xử lý và dấu vết riêng. 

A10 • dữ liệu giả lập • không có PII thật 

Trang 1/7 



---

<!-- page-1 -->

**CLINIC OPS / A10 TEST DOCUMENT** 

**TWO COLUMNS** 

**Sổ tay vận hành hai cột** 

# **Mục 3: Quản lý luồng tiếp nhận theo nhóm điều kiện** 

## **3.1 Phân loại ban đầu** 

## **3.5 Theo dõi chất lượng** 

Mẫu tiếp nhận được phân nhóm theo kênh: trực tiếp, giao nhận và chuyển nội bộ. Mỗi nhóm có mức độ ưu tiên khác nhau. 

Đơn vị có thể đo số lỗi theo loại: thiếu dữ liệu, sai kiểu, chữ nhòe, dữ liệu trùng. Theo dõi theo ngày giúp phát hiện nguồn bất thường. 

## **3.2 Kiểm tra tính đầy đủ** 

## **3.6 Gắn metadata** 

Đơn ghi nhận phải có mã quy trình, danh mục kiểm tra và trạng thái xử lý. Thiếu một trường bắt buộc không được diễn giải là giá trị rỗng hợp lệ. 

Mỗi đơn vị tài liệu có source, page và section. Metadata này được lưu cùng kết quả extraction để dễ kiểm tra nguyên nhân lỗi. 

## **3.3 Xử lý trường hợp ngoại lệ** 

## **3.7 Giới hạn xử lý** 

Khi biểu mẫu bị nhòe hoặc có chữ viết tay, nhân viên tạo yêu cầu kiểm tra lại. Nội dung chưa xác nhận không được đưa vào hồ sơ đã duyệt. 

Không suy đoán dữ liệu bị mất. Nếu chưa đủ bằng chứng, đánh dấu cần kiểm tra lại thay vì chuyển tự động sang trạng thái hoàn tất. 

## **3.4 Khóa sổ** 

## **3.8 Kiểm toán nội bộ** 

Sau thời hạn tiếp nhận, hệ thống đối chiếu số lượng mẫu giữa các ca. Hồ sơ có lỗi được tách sang danh sách cần xử lý. 

Cần giữ đường dẫn tới tài liệu nguồn và trạng thái từng đơn vị. Báo cáo cuối chỉ tổng hợp những bước thực tế đã chạy. 

## **GHI CHÚ CHÉO - ĐỌC SAU HAI CỘT** 

Thứ tự đọc chuẩn: hết cột trái rồi mới tới cột phải. Đây là trang thử reading-order khi trích xuất text từ PDF. 

A10 • dữ liệu giả lập • không có PII thật 

Trang 2/7 



---

<!-- page-2 -->

## Phụ lục giá dịch vụ - Nhóm A

## BẢNG A - DỊCH VỤ TIẾP NHẬN / CÙNG SECTION

Bảng A bắt đầu tại trang này và tiếp tục ở trang kế tiếp.

| Mã dịch vụ   | Tên dịch vụ / hạng mục   | Đơn vị   |   Đơn giá (VND) |
|--------------|--------------------------|----------|-----------------|
| A-01         | Khám tổng quát           | lượt     |          75,000 |
| A-02         | Xét nghiệm sinh hóa      | lượt     |         100,000 |
| A-03         | Xét nghiệm huyết học     | mẫu      |         125,000 |
| A-04         | Chẩn đoán hình ảnh       | lượt     |         150,000 |
| A-05         | Tư vấn dinh dưỡng        | lượt     |         175,000 |
| A-06         | Kiểm tra chỉ số          | mẫu      |         200,000 |
| A-07         | Tái khám định kỳ         | lượt     |         225,000 |
| A-08         | Đọc kết quả              | lượt     |         250,000 |
| A-09         | Đánh giá dấu hiệu        | mẫu      |         275,000 |
| A-10         | Sàng lọc cơ bản          | lượt     |         300,000 |
| A-11         | Ghi nhận hồ sơ           | lượt     |         325,000 |
| A-12         | Tư vấn sức khỏe          | mẫu      |         350,000 |
| A-13         | Kiểm tra mẫu             | lượt     |         375,000 |
| A-14         | Kiểm tra huyết áp        | lượt     |         400,000 |

Nguồn thử nghiệm: danh mục phòng khám giả lập. Cùng mã BẢNG A, cùng section và cùng schema. Hệ thống có thể xem xét nối các trang này.

<!-- image -->

---

<!-- page-3 -->

## Phụ lục giá dịch vụ - Nhóm A

## BẢNG A - DỊCH VỤ TIẾP NHẬN / CÙNG SECTION

Trang tiếp nối cùng một bảng logic (A-01 đến A-28).

Tiêu đề giữ nguyên để phục vụ quy tắc stitch có chủ đích.

| Mã dịch vụ   | Tên dịch vụ / hạng mục   | Đơn vị   |   Đơn giá (VND) |
|--------------|--------------------------|----------|-----------------|
| A-15         | Xử lý dữ liệu            | mẫu      |         425,000 |
| A-16         | Khám tổng quát           | lượt     |         450,000 |
| A-17         | Xét nghiệm sinh hóa      | lượt     |         475,000 |
| A-18         | Xét nghiệm huyết học     | mẫu      |         500,000 |
| A-19         | Chẩn đoán hình ảnh       | lượt     |         525,000 |
| A-20         | Tư vấn dinh dưỡng        | lượt     |         550,000 |
| A-21         | Kiểm tra chỉ số          | mẫu      |         575,000 |
| A-22         | Tái khám định kỳ         | lượt     |         600,000 |
| A-23         | Đọc kết quả              | lượt     |         625,000 |
| A-24         | Đánh giá dấu hiệu        | mẫu      |         650,000 |
| A-25         | Sàng lọc cơ bản          | lượt     |         675,000 |
| A-26         | Ghi nhận hồ sơ           | lượt     |         700,000 |
| A-27         | Tư vấn sức khỏe          | mẫu      |         725,000 |
| A-28         | Kiểm tra mẫu             | lượt     |         750,000 |

Nguồn thử nghiệm: danh mục phòng khám giả lập. Cùng mã BẢNG A, cùng section và cùng schema. Hệ thống có thể xem xét nối các trang này.

<!-- image -->

---

<!-- page-4 -->

## Phụ lục giá vật tư - Nhóm B

## BẢNG B - VẬT TƯ TIÊU HAO / SECTION MỚI

Cùng tên cột với bảng A nhưng khác ý nghĩa nghiệp vụ. TUYỆT ĐỐI không nối mù.

| Mã dịch vụ   | Tên dịch vụ / hạng mục   | Đơn vị   |   Đơn giá (VND) |
|--------------|--------------------------|----------|-----------------|
| B-01         | Ống lấy mẫu              | hộp      |          17,000 |
| B-02         | Găng khám                | gói      |          34,000 |
| B-03         | Khẩu trang y tế          | hộp      |          51,000 |
| B-04         | Túi chứa mẫu             | gói      |          68,000 |
| B-05         | Hộp đựng mẫu             | hộp      |          85,000 |
| B-06         | Kim lấy mẫu              | gói      |         102,000 |
| B-07         | Ống tiêm                 | hộp      |         119,000 |
| B-08         | Bông y tế                | gói      |         136,000 |
| B-09         | Tem nhận diện            | hộp      |         153,000 |
| B-10         | Lọ nhựa thử              | gói      |         170,000 |
| B-11         | Hộp carton               | hộp      |         187,000 |
| B-12         | Khay bảo quản            | gói      |         204,000 |
| B-13         | Nắp bảo vệ               | hộp      |         221,000 |
| B-14         | Miếng dán                | gói      |         238,000 |
| B-15         | Gạc vô khuẩn             | hộp      |         255,000 |

Ví dụ phản chứng: BẢNG A và BẢNG B đều có 4 cột tương tự, nhưng một bảng là dịch vụ, bảng còn lại là vật tư. Kết quả mong muốn: hai DataFrame độc lập.

---

<!-- page-5 -->

## PHIU ĐĂNG KÝ TIP NHÂN MÃU

Tài liu già lp - trang scan không có text layer

Mã hô sơ:

|                      | TEST-2026-014                    |
|----------------------|----------------------------------|
| Tên khách (gi lp):   | NGUYN VĂN MÃU                    |
| Đin thoi (gi lp):    | 000 000 0060                     |
| Mã đnh danh (gi lp): | 000000000000                     |
| Loi mãu:             | U                                |
| Ngày tip nhn:        | 23/10/2026                       |
| Ghi chú:             | Ch dùng đ kim th OCR và PII gate |

KÝ XÁC NHÂN:

---

<!-- page-6 -->

# **PHỤ LỤC CHỜ BỔ SUNG** 

## N/A 

Trang trống để kiểm tra quality gate - dữ liệu giả lập 

