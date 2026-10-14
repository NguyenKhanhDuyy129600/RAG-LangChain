# A7 — OCR & Unicode · OVERVIEW

> Đọc file này **trước** khi mở `A7_IMPLEMENTATION.md`. Không có code. Mục tiêu: hiểu bài toán, chỗ đứng trong hệ, production, và gap — rồi mới BUILD.
> Implementation: [`A7_IMPLEMENTATION.md`](A7_IMPLEMENTATION.md)

## A. Big Picture

**Doanh nghiệp đang giải:** phòng khám (và sau này Auto Fill hóa đơn) nhận tài liệu **không đồng nhất**. Một phần là file máy tạo (có chữ sẵn). Một phần là **giấy scan / ảnh** — máy chỉ thấy điểm ảnh. Bot RAG chỉ tìm được nếu đã có **chữ**. Không có chữ thì không chunk, không embed, không trả lời từ nguồn đó.

**A7 nằm đâu:** Phase A = **đưa tài liệu vào hệ**. A0 đã dựng thác nước 4 tầng (rẻ → đắt). A1 nhận “loài” file. Tới scan, tầng đắt hơn (Tier 2, OCR tại máy) **được dành chỗ sẵn** nhưng code hiện trả `ocr-stub`: biết phải OCR, **chưa đọc**. A7 lấp đúng chỗ đó.

```
Khách / lễ tân gửi file
        │
        ▼
  A1 nhận loài: digital | scan | form | hỏng
        │
        ├── digital → A0 T1/T2 lấy chữ sẵn (PyMuPDF / Docling)
        ├── form    → A0 tạm skip (không phải bài trích form)
        └── scan    → ★ A7: ảnh → chữ → NFC
                          CER chỉ ở lab, khi có đáp án — không phải bước mọi file
                          │
                          ▼
                    A6 dọn rác (nếu cần) → kho tìm kiếm (embed, đã có từ V1)
```

**Vì sao cần component này:** cascade không đủ nếu tầng OCR là giả. Clinic thật đầy phiếu/SOP scan. Auto Fill hóa đơn cũng là ảnh.

**Nếu không có A7:** mọi scan biến thành “không có nội dung”. Bot chỉ trả lời từ PDF digital / Excel — lệch thực tế quầy (giấy). Hoặc ai đó copy OCR dump bẩn vào kho → giá `4.5O0.OOO` (chữ O) phá lookup A5.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước A7** | Digital: lấy chữ được. Bảng: DataFrame + lookup vs embed (A5). Text bẩn: cleaner (A6). Scan: `probe` = scan → dispatcher **T2 / không ok / skip = ocr-stub**. |
| **Vấn đề** | Nhánh scan **đứt**. Tiếng Việt có thể lưu hai kiểu mã (cùng mặt chữ). Chưa tách “OCR chạy được” với “chữ đủ sạch để vào kho”. |
| **A7 thêm** | OCR thật → chuỗi chữ; **NFC** gom về một dạng mã. **CER** chỉ khi có đáp án (lab), không gắn vào quyết định mọi file. |
| **Sau A7** | Scan ra chữ thay vì stub. File mới: `ok` = OCR chạy ra chữ, không phải “đã đo CER”. Chưa có gate chất lượng ingest, chưa xử lý PII trên text. |

```
TRƯỚC                         SAU A7
scan ──► ocr-stub ──► trống    scan ──► chữ + NFC
                               CER: nhánh lab riêng, không nằm trên mũi tên runtime
digital ──► markdown ──► kho   digital ──► như cũ
                               scan chữ ──► cùng đường kho (sau A6/A8/A9)
```

---

## C. Input → Process → Output

Không phải “file vào, magic ra”. Trách nhiệm A7 **hẹp**.

| Bước | Dữ liệu | Việc | Không phải việc A7 |
|---|---|---|---|
| Vào | PDF (hoặc ảnh trang) đã **probe = scan**, hoặc text OCR thô / dump | — | Không nhận diện loài (A1). Không parse bảng digital (A3/A4). |
| Xử lý 1 | Ảnh trang | **OCR** → chuỗi ký tự (đoán) | Không xóa watermark bằng regex trên ảnh (A6 không làm được việc này). |
| Xử lý 2 | Chuỗi | **NFC** — một dạng mã Unicode cho cùng mặt chữ | Không đổi nghĩa câu. Không đảm bảo vector embed đổi hay khớp. |
| Lab (tách khỏi runtime) | Cặp đáp án + chữ OCR | **CER** = tỉ lệ ký tự sai | Không chạy khi file mới không có đáp án. Không set `dispatcher.ok` bằng CER. |
| Ra (runtime) | Chữ sau NFC | **OCR chạy thành công** = engine trả chữ (không stub, không rỗng). **Đủ chất lượng để ingest** là câu hỏi khác — A7 không gắn heuristic chất lượng. | Không embed trong A7. |

**Hai tín hiệu, đừng gộp:** gọi OCR xong ≠ chữ đã an toàn cho kho. A7 chỉ thay stub bằng chữ thật + NFC. CER là báo cáo lab. **Nếu pipeline hiện tại tự index khi `dispatcher.ok=True`, cần tạm chặn nhánh dữ liệu scan chưa qua A8/A9 hoặc giới hạn rõ trong môi trường demo; không dùng `ok` làm quyền ingest.**

---

## D. Connection Map

Không học OCR vì “có tool hay”. Học vì **chỗ trống trên xương cascade**.

| Liên hệ | Vì sao dính A7 |
|---|---|
| **A0 / A1** | A1 nói *đây là scan*. A0 đã vẽ: scan → Tier 2 OCR. A7 **thực thi** ô đó. Sai loài (tưởng digital) → `get_text()` rỗng hoặc OCR oan. |
| **A5** | Giá = fact lookup. OCR nhầm `0`/`O`, `5`/`S` → số sai trước khi tới bảng. A7 không thay lookup; nó **đừng làm hỏng chữ**. |
| **A6** | Clean footer/nav trên **chữ đã có**. Scan chưa OCR thì A6 không có việc. Watermark **vẽ trên ảnh scan** ≠ footer text — A7 có thể đọc nhầm chữ đè; xóa ảnh sâu không phải A6/A7. |
| **A8** | PII trên **text đã có** là bài sau — A8 không trích PDF form. Trước khi gửi ảnh sang OCR cloud phải xét quyền dữ liệu gốc; session này dùng OCR **local**, ảnh không rời máy. |
| **A9** | “Chữ đủ sạch để vào kho” không làm ở A7. CER lab không thay gate đó. |
| **A10** | Nhiều trang scan → OCR từng trang, tính tiền/tầng. A7 làm **một** đơn vị (thường page-0 như dispatcher hiện tại). |
| **A11 / B3** | Đo cả hệ (Ragas) trước/sau ingest. OCR bẩn làm retrieval tệ — A11 sẽ **lộ** nếu A7 yếu. |
| **D5** | Người duyệt khi máy không chắc — không thuộc scope A7. `ok` ở đây không phải cổng duyệt. |
| **C7** | Redact + quyền truy cập — sau A8. |

Luồng ý:

```
A1 phân loại → A7 chữ từ ảnh → A6 dọn text → A8 kiểm tra PII → A9 kiểm tra chất lượng → kho (V1) → A11 đánh giá
```

---

## E. Production Reality

Doanh nghiệp **không** chạy CER trên mọi file khách (không có đáp án). Họ tách **lab** và **vận hành**.

**Cách làm phổ biến**

1. **OCR tại máy** (RapidOCR / Tesseract / Paddle, hoặc Docling bọc sẵn) — rẻ, dữ liệu không gửi cloud. Đủ cho SOP/phiếu rõ.
2. **OCR cloud / Vision API** — scan cực mờ, chữ viết tay, hóa đơn phức tạp. Đắt, latency, có khi cấm vì bảo mật y tế.
3. **Hai tầng:** local trước; fail mới trả phí — **đúng tinh thần cascade A0**, A7 mới lấp tầng local.

**Khi chọn đơn giản:** chữ in rõ, tiếng Việt font thường, chấp nhận sai vài ký tự không phải giá/PII → một engine local + NFC là đủ. **Không** train model clinic, không hai engine song song “cho vui”.

**Khi fallback:** ảnh mờ, CER lab cao trên *cùng loại* tài liệu, hoặc (sau này) confidence engine thấp → OCR khác / người gõ / **không đưa vào bot**.

**Tín hiệu quyết định**

| Tín hiệu | Dùng khi | A7 có không |
|---|---|---|
| CER so đáp án | Chọn engine, chỉnh ngưỡng, báo cáo chất lượng | Có trên fixture/gold nhỏ |
| Confidence từng dòng (engine trả) | File mới, không gold | Chưa bắt buộc |
| Heuristic rác (`???`, quá ngắn) | Online | Chủ yếu **A9** |
| Người review / khiếu nại | Sai tiền, sai tên | Tinh thần A11/B3; UI **D5** |

**Failure mode (đủ để sợ đúng chỗ)**

- Nhầm số / SKU → lookup A5 sai.
- OCR dính watermark, footer scan → nhiễu retrieve (A6 một phần, không hết).
- NFD/NFC lệch → so chuỗi có thể thất bại dù mắt đọc giống. NFC không đảm bảo embedding đổi.
- Dump OCR rác vào kho → bot nói bậy tự tin.
- Phiếu có PII mà OCR rồi embed → **A8 chưa có**, đây là lỗ bảo mật nếu deploy sớm.

**Trade-off:** local hay cloud phụ thuộc chất lượng engine, loại tài liệu, chi phí và việc ảnh có được phép rời máy không. Cloud không mặc định mạnh hơn. Latency OCR thường chậm hơn PyMuPDF. Một engine local đủ cho session này — không thêm engine thứ hai.

---

## F. Demo vs Production

| | Session A7 (demo) | Production |
|---|---|---|
| **Build thật** | Thay `ocr-stub` bằng OCR local + NFC; đo CER khi **có** cặp đáp án | Thêm: confidence, queue, PII, gate rác, per-page, cost, audit |
| **Fixture mô phỏng** | `clinic_scan_mo.pdf` = ảnh mờ, 0 lớp chữ. `clinic_font_loi_tieng_viet.pdf` = lệch Unicode. `ocr_rac_clinic.txt` / dump OCR = đầu ra bẩn (O/0, SĐT) | Khách gửi file lạ, không kèm đáp án, nhiều trang, PII thật |
| **Giả định fixture** | Biết trước file nào scan; gold vài dòng **tự gõ/có sẵn**; dispatcher đang **page-0** | Probe phải đúng; gold không đi kèm file; phải per-page (A10) |
| **Cấm** | Coi `jiwer.cer` trên 1 file học = “mọi scan đã được kiểm” | CER lab ≠ chất lượng từng file live |

---

## G. Production Gap + Future Learning

**Nếu deploy đúng output A7 hôm nay**

| Fail / chưa đảm bảo | Vì sao | Học / siết ở đâu |
|---|---|---|
| Scan nhiều trang chỉ xử lý trang đầu | Dispatcher A0: `unit = page-0` | **A10** |
| File rác vẫn có thể `ok` nếu engine trả chữ | `ok` = OCR chạy ra chữ, không phải chất lượng ingest | **A9** |
| SĐT trên phiếu scan vào kho | A7 chưa xử lý PII trên text | **A8**, redact **C7** |
| Không biết file live “tin được không” | Không confidence, không người duyệt — không thuộc A7 | **A9**, **D5** |
| OCR local fail ảnh siêu xấu | Chưa gọi paid OCR thật | Ô T3 A0 vẫn **stub** (cấm API lúc học); paid thật khi có nhu cầu cost **A10** |
| Không biết ingest mới có giúp bot không | Chưa re-eval corpus | **A11**, CI **B3** |
| Train OCR riêng chữ phòng khám | Overengineer so với JD/core | **Không** trong lộ trình |

**Overengineer — đừng làm ở A7:** hai OCR song song không đo; tự viết edit distance (đã có `jiwer`); pipeline ảnh OpenCV dài; gọi GPT Vision cho mọi scan.

---

Đủ bức tranh → mở [`A7_IMPLEMENTATION.md`](A7_IMPLEMENTATION.md) (API, fixture, PROVE). Chat dạy: invariant + data flow trước, code sau.
