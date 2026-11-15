# P2.2 VALIDATE — Decision Log

## Cách làm (production-style)
- Format: `phonenumbers` (Google libphonenumber), region="VN"
- Phân loại: TOLL_FREE → KEEP, MOBILE/FIXED → REDACT
- Không keyword heuristic, không negative context
- Trả về Enum: KEEP / REDACT / REVIEW / DROP

## Kết quả test hồ sơ khách hàng thực tế
| Candidate | Entity | Action | Đúng? |
|---|---|---|---|
| maianh.nguyen@gmail.com | EMAIL_ADDRESS | REDACT | ✅ |
| 0901234567 | PHONE_NUMBER | REDACT | ✅ |
| 1800.0000 | PHONE_NUMBER | KEEP (toll-free) | ✅ |
| 0912345678 (mã đơn) | PHONE_NUMBER | REDACT | ⚠️ FP đã biết |

## Gap đã biết (defer)
- **FP mã đơn**: 10 số format SĐT nhưng là mã đơn → bị REDACT nhầm.
  - Hướng production: (1) field-level metadata (Auto Fill Full), (2) NER/LLM classify text tự do (C7), (3) REVIEW khi không chắc (D5).
- **Tên/Địa chỉ VN**: chưa catch được (Presidio default EN). Cần NER tiếng Việt — C7 hoặc defer.
- **CCCD**: chưa có recognizer. C7 sẽ code.

## Không làm trong P2 (đúng scope)
- Không code CCCDRecognizer
- Không setup NER tiếng Việt
- Không keyword whack-a-mole

## Phase A — Gap đã biết
- `extra_fields` rỗng khi form đủ 5 field required → Layer 3 (LLM) không chạy.
- Đây là trade-off của cascade: tiết kiệm $0, miss field lạ.
- Production fix: tách "extra field extraction" khỏi "required field extraction",
  hoặc dùng LLM Vision ở Auto Fill Full.