from dotenv import load_dotenv
load_dotenv()

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.predefined_recognizers import PhoneRecognizer
from ingestion.pii import analyze_pii, configure_analyzer
import re
import instructor
from openai import OpenAI
from pydantic import BaseModel, Field, create_model
from typing import Optional


class CustomerPII(BaseModel):
    ho_ten: Optional[str] = None
    cccd: Optional[str] = None
    sdt: Optional[str] = None
    email: Optional[str] = None
    dia_chi: Optional[str] = None
    extra_fields: dict[str, str] = Field(default_factory=dict)


client = instructor.from_openai(OpenAI())

LABEL_PATTERNS = {
    "ho_ten": r"(?:Họ và tên|Họ tên|Tên khách|Tên)\s*:\s*([^,\n]+?)(?:,|\n|$)",
    "cccd": r"(?:Số CCCD|CCCD|CMND|Căn cước)\s*:\s*(\d{9,12})",
    "dia_chi": r"(?:Địa chỉ|Đ/c|Nơi ở)\s*:\s*(.+?)(?:\n|$)",
}


def pii_layer_1_detect(text: str, analyzer):
    results = analyzer.analyze(
        text,
        language="en",
        entities=["PHONE_NUMBER", "EMAIL_ADDRESS"],
    )
    found = {}
    for r in results:
        value = text[r.start:r.end].strip()
        if r.entity_type == "PHONE_NUMBER":
            found["sdt"] = value
        if r.entity_type == "EMAIL_ADDRESS":
            found["email"] = value
    return found


def pii_layer_2_detect(text: str):
    found = {}
    for field, pattern in LABEL_PATTERNS.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            found[field] = match.group(1).strip()
    return found


def pii_layer_3_detect_llm(text: str, missing_fields: list[str]) -> dict:
    field_defs = {f: (Optional[str], None) for f in missing_fields}
    field_defs["extra_fields"] = (dict[str, str], {})
    DynamicSchema = create_model("ExtractedPII", **field_defs)

    result = client.chat.completions.create(
        model="gpt-4o-mini",
        response_model=DynamicSchema,
        messages=[
            {
                "role": "system",
                "content": (
                        f"Trích xuất các field: {missing_fields} từ text. "
                        "Field lạ (không nằm trong list) → ghi vào extra_fields dạng {tên_field: giá_trị}. "
                        "Nếu field không có trong text → để null. "
                        "TUYỆT ĐỐI KHÔNG BỊA giá trị — nếu không chắc, để null. "
                        "Nếu text bị lỗi ký tự (mất dấu tiếng Việt), vẫn cố trích xuất nhưng đánh dấu null nếu không chắc."
                ),
            },
            {"role": "user", "content": text},
        ],
    )
    return result.model_dump(exclude_none=True)


def extract_pii(text: str, analyzer, required_field) -> CustomerPII:
    found = {}
    found.update(pii_layer_1_detect(text, analyzer))
    found.update(pii_layer_2_detect(text))

    missing = [f for f in required if f not in found]

    print(f"[DEBUG] Layer 1+2 found: {list(found.keys())}")
    print(f"[DEBUG] Missing: {missing}")

    if missing:
        llm_result = pii_layer_3_detect_llm(text, missing)
        for key, value in llm_result.items():
            if key not in found:
                found[key] = value

    return CustomerPII(**found)


        



    




if __name__ == "__main__":
    analyzer = configure_analyzer(AnalyzerEngine())

    customer_form = """
|                      | TEST-2026-014                    |
|----------------------|----------------------------------|
| Tên khách (gi lp):   | NGUYN VĂN MÃU                    |
| Đin thoi (gi lp):    | 000 000 0060                     |
| Mã đnh danh (gi lp): | 000000000000                     |
| Loi mãu:             | U                                |
| Ngày tip nhn:        | 23/10/2026                       |
| Ghi chú:             | Ch dùng đ kim th OCR và PII gate |
    """

    result = extract_pii(customer_form, analyzer)
    print(result.model_dump_json(indent=2))
    print(make_token("PHONE_NUMBER", value = "0928381741"))
    required_field = ["ho_ten", "cccd", "sdt", "email", "dia_chi"]
