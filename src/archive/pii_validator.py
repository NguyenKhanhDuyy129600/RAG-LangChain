import re
from enum import Enum
from ingestion.pii import analyze_pii, configure_analyzer
from presidio_analyzer import AnalyzerEngine
import phonenumbers

class PIIAction(str, Enum):
    KEEP = "KEEP"       # Giữ nguyên (hotline công khai)
    REDACT = "REDACT"   # Che (SĐT cá nhân)
    REVIEW = "REVIEW"   # Không chắc, đẩy người duyệt
    DROP = "DROP"       # Không phải PII (số tiền, mã đơn)

# Danh sách ngoại lệ (Allowlist) cần giữ nguyên
ALLOWLIST_PHONES = {"1800.0000", "1900.8811"} 


def validate_phone(text: str, candidate) -> PIIAction:
    candidate_text = text[candidate.start:candidate.end]

    # 1. Allowlist — policy kinh doanh, không phải heuristic
    if candidate_text in ALLOWLIST_PHONES:
        return PIIAction.KEEP

    # 2. Format — dùng thư viện chuẩn Google libphonenumber
    try:
        parsed = phonenumbers.parse(candidate_text, "VN")
    except phonenumbers.NumberParseException:
        return PIIAction.DROP  # Không parse được → không phải SĐT

    if not phonenumbers.is_valid_number(parsed):
        return PIIAction.DROP  # Sai đầu số/độ dài → không phải SĐT

    # 3. Phân loại đường dây
    number_type = phonenumbers.number_type(parsed)
    if number_type == phonenumbers.PhoneNumberType.TOLL_FREE:
        return PIIAction.KEEP  # Tổng đài công khai → giữ

    # 5. Là SĐT cá nhân chắc chắn → che
    return PIIAction.REDACT


def get_context(text: str, start: int, end: int, window = 30) -> str:
    text = text.lower()
    start_context = max(0, start - window)
    end_context = min(len(text), end + window)
    context = text[start_context:end_context]
    return context

def filter_valid_pii(text: str, analyzer_rs: list, pii_types: set) -> list:
    decisions = []
    for r in analyzer_rs:
        if r.entity_type not in pii_types:
            continue
        candidate_text = text[r.start:r.end]

        if r.entity_type == "PHONE_NUMBER":
            action = validate_phone(text, r)

        elif r.entity_type == "EMAIL_ADDRESS":
            action = PIIAction.REDACT
        else:
            action = PIIAction.REVIEW

        if action != PIIAction.DROP:
            decisions.append({
                "text": candidate_text,
                "entity": r.entity_type,
                "action": action.value,
            })    

    return decisions


if __name__ == "__main__":
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.predefined_recognizers import PhoneRecognizer

    analyzer = configure_analyzer(AnalyzerEngine())
    PII_TYPES = {"PHONE_NUMBER", "EMAIL_ADDRESS"}    

    customer_profile = """
    Họ và tên: Nguyễn Thị Mai Anh
    Số điện thoại liên hệ: 0901234567
    Email: maianh.nguyen@gmail.com
    Hotline: 1800.0000
    Mã đơn thuốc: 0912345678
    Tổng bill: 350.000 VNĐ
    """

    results = analyze_pii(customer_profile, analyzer, PII_TYPES)

    print("=== RAW (Presidio) ===")
    for r in results:
        print(f"- {customer_profile[r.start:r.end]} ({r.entity_type}, score={r.score:.2f})")

    decisions = filter_valid_pii(customer_profile, results, PII_TYPES)

    print("\n=== DECISIONS (Production-style) ===")
    for d in decisions:
        print(f"- {d['text']} ({d['entity']}) → {d['action']}")