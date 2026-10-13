# A8 — PII Gate · OVERVIEW

> Đọc file này **trước** khi mở `A8_IMPLEMENTATION.md`. Không có code.
> Implementation: [`A8_IMPLEMENTATION.md`](A8_IMPLEMENTATION.md)
> Map: ô **PII** trên `roadmap_docs/SYSTEM_MAP.md`.

## A. Big Picture

**Doanh nghiệp đang giải:** phòng khám có phiếu khách, form, tin nhắn — thường kèm **SĐT, CCCD, tên**. Bot RAG nếu **embed** đoạn đó vào kho chung thì nhân viên / chatbot có thể lục lại PII bằng câu hỏi thường. Đó là lỗ bảo mật, không chỉ “rác text”.

**A8 nằm đâu:** sau khi đã có **chữ** (digital parse hoặc OCR A7), có thể sau clean A6. **Trước** embed / index bot. A8 **không** trích PDF form (A0 form vẫn skip). A8 **không** redact đầy đủ + ACL quyền xem — đó là **C7**.

```
Chữ đã có (digital / OCR + NFC)
        │
        ▼
   ★ A8: có PII trên text? ──► có  → không đưa vào index bot (skip embed)
        │
        └── không → tiếp A9 (chất lượng) → kho
```

**Nếu không có A8:** phiếu scan OCR xong (`ok=True` ở A7) vẫn có thể vào kho → bot trả SĐT/CCCD.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước A8** | A7: scan → chữ + NFC; `ok` = OCR ra chữ. A6: cleaner (chưa nối dispatcher). Chưa có cổng PII. |
| **Vấn đề** | Text có PII và text “sạch cấu trúc” cùng đường vào embed. |
| **A8 thêm** | Phân tích text bằng Presidio (local) → **gate**: phát hiện PII theo policy → **không embed** đoạn/file đó vào bot. |
| **Sau A8** | Có tín hiệu “có PII → chặn index bot”. Chưa che chữ để lưu kho an toàn (C7). Chưa gate rác/garbled (A9). |

```
TRƯỚC                              SAU A8
chữ ──► (có thể) embed            chữ ──► soi PII ──► có PII → skip bot index
                                                      không → tiếp A9 / kho
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải A8 |
|---|---|---|---|
| Vào | `str` text đã có (từ dispatcher markdown / OCR) | — | Không OCR lại; không probe loài |
| Xử lý | Text | **Presidio analyze** → danh sách entity (PHONE, ID…) | Không tự viết bộ regex lớn thay Presidio |
| Ra | Quyết định gate: cho đi tiếp / skip embed + lý do | `skip_reason` kiểu `pii` | Không redact + lưu bản che (C7). Không JWT/ACL |

**Ba tín hiệu, đừng gộp**

| Tín hiệu | Nghĩa |
|---|---|
| OCR / parse `ok` | Lấy được chữ |
| PII gate pass (A8) | Text **không** bị policy chặn vì PII |
| Ingest-ready | Còn A9 (chất lượng) + quyết định sản phẩm — **không** = chỉ hết A8 |

---

## D. Connection Map

| Liên hệ | Vì sao dính A8 |
|---|---|
| **A1 form** | Form hay có PII — A0 tạm skip form; A8 xử lý PII trên **text**, không phải bài điền form. |
| **A7** | OCR xong mới có chữ để soi. Gửi ảnh OCR **cloud** phải xét quyền dữ liệu **trước** OCR; A7 đang local. |
| **A6** | Clean footer/nav không thay PII gate. Có thể clean rồi mới soi, hoặc soi trên text thô — policy session: soi trước khi embed. |
| **A9** | Rỗng / rác / metadata — bài sau. File không PII vẫn có thể rác. A9 ≠ validate `qty×giá` (Auto Fill v0). |
| **Auto Fill v0** | Cross-field tiền trên hóa đơn — checkpoint build, không phải A8. |
| **C7** | Redact thật + quyền ai được xem bản gốc. A8 chỉ **chặn vào index bot**. |
| **D5** | Người duyệt case xám — không thuộc A8. |

---

## E. Production Reality

**Phổ biến:** detect (Presidio / cloud DLP) → policy (block / redact / quarantine) → audit log. Y tế / phòng khám thường **cấm** đưa PII vào kho chat chung.

**A8 chọn mức tối thiểu:** detect + **block embed bot**. Đủ Pareto “PII không vào index”.

**Trade-off:** chặn cả file khi có 1 SĐT thì an toàn hơn nhưng mất SOP hữu ích trên cùng trang — production đôi khi tách section; session này giữ **gate đơn giản** (có PII trên text unit → skip), không tách trang phức tạp (A10).

---

## F. Demo vs Production

| | Session A8 (demo) | Production |
|---|---|---|
| **Build** | Presidio analyze + gate skip embed trong dispatcher | Recognizer VN tinh chỉnh, queue, redact C7, ACL |
| **Fixture** | `clinic_phieu_khach_co_pii.pdf` — PII **synthetic** | PII thật, đa ngôn ngữ, false positive/negative |
| **Cấm** | Coi “đã chạy Presidio” = đã redact + đủ compliance | Block index ≠ đã xử lý pháp lý toàn phần |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có A8 | Học ở |
|---|---|
| Che PII rồi vẫn lưu / trả lời có kiểm soát | **C7** |
| Chữ rác không PII vẫn embed | **A9** |
| Form fillable / quyền gửi cloud | A0 skip form; policy OCR cloud — vận hành, không mở rộng A8 |
| Đo bot có còn lộ PII sau ingest | **A11** / eval |

**Overengineer — đừng làm ở A8:** tự viết hàng trăm regex; train NER riêng; gọi GPT để “tìm PII” mọi file; làm full ACL.

---

Đủ bức tranh → [`A8_IMPLEMENTATION.md`](A8_IMPLEMENTATION.md). **GATE A7 vẫn làm trước** khi BUILD A8.
