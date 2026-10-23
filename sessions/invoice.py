from pydantic import BaseModel, Field, ValidationError


class InvoiceLine(BaseModel):
    qty: int = Field(gt=0, description="Quantity must be greater than 0")
    unit_price: int = Field(ge=0, description="Unit price must be greater than or equal to 0")
    line_total: int = Field(gt=0, description="Line total must be greater than 0")


class Invoice(BaseModel):
    lines: list[InvoiceLine] = Field(min_length=1, description="List of invoice lines")
    invoice_total: int = Field(gt=0, description="Invoice total must be greater than 0")

TOLERANCE = 1  # VND, chấp nhận lệch tối đa 1 đồng do làm tròn
def validate_invoice(invoice: dict) -> dict:
    """
    Validate an invoice dict.

    Returns:
        {
            "status": "ok" | "error",
            "errors": [
                {"line"?: int, "field": str, "reason": str},
                ...
            ]
        }

    Notes:
        - "line" is 1-based and present only for line-level errors.
        - "line" is for display; do NOT use it to index the lines list.
    """
    errors: list[dict] = []

    # 1. Schema validation (types, required fields, field constraints)
    try:
        validated = Invoice(**invoice).model_dump()
    except ValidationError as e:
        for error in e.errors():
            errors.append({
                "field": ".".join(str(x) for x in error["loc"]),
                "reason": error["msg"],
            })
        return {"status": "needs_review", "errors": errors}

    # 2. Business logic — two independent checks
    total = 0
    for i, line in enumerate(validated["lines"], start=1):
        total += line["line_total"]
        if abs(line["line_total"] - (line["qty"] * line["unit_price"])) > TOLERANCE:
            errors.append({
                "line": i,
                "field": "line_total",
                "reason": "invalid_total",
            })

    if abs(total - validated["invoice_total"]) > TOLERANCE:
        errors.append({
            "line": None,
            "field": "invoice_total",
            "reason": "invalid_invoice_total",
        })

    return {
        "status": "needs_review" if errors else "ok",
        "errors": errors
    }

def normalize_vnd(value: str) -> int | None:
    if not isinstance(value, str):
        return None
    is_nagative = False
    if value.startswith("-"):
        is_nagative = True
        value = value[1:]

    value = value.lower().strip()
    value = value.replace("vnđ","").replace("vnd","").replace("đ","").replace("d","")
    value = value.replace(" ","").replace(".","").replace(",","")

    try:
        result = int(value)
        return -result if is_nagative else result
    except ValueError:
        return None

def process_invoice(raw_data: dict) -> dict:
    cleaned_data = {
        "lines": [],
        "invoice_total": None
    }

    for line in raw_data.get("lines", []):
        cleaned_line = {
            "qty": int(line.get("qty", 0)),
            "unit_price": normalize_vnd(line.get("unit_price", "")),
            "line_total": normalize_vnd(line.get("line_total", ""))
        }
        cleaned_data["lines"].append(cleaned_line)

    cleaned_data["invoice_total"] = normalize_vnd(raw_data.get("invoice_total", ""))
    
    return validate_invoice(cleaned_data)


if __name__ == "__main__":
        from invoice import process_invoice
        
        def mock_ocr_extractor(text: str) -> dict:
            """
            Giả lập bước OCR/Extraction (Bước 2 của Brief).
            Trong thực tế, hàm này sẽ gọi LLM (GPT-4o, Claude) hoặc dùng Regex/Thư viện OCR.
            Ở v0 này, ta hardcode trả về dict để test luồng validation.
            """
            # Giả sử LLM đã đọc đoạn text thô và trả về JSON này
            return {
                "lines": [
                    {"qty": "2", "unit_price": "50.000 VNĐ", "line_total": "100.000 VNĐ"},
                    {"qty": "3", "unit_price": "30.000 VNĐ", "line_total": "90.000 VNĐ"}
                ],
                "invoice_total": "190.000 VNĐ"
            }
        
        raw_ocr_text = """
        HÓA ĐƠN BÁN HÀNG
        2. Số lượng 2, Đơn giá 50.000 VNĐ
        3. Số lượng 3, Đơn giá 30.000 VNĐ
        Tổng cộng: 190.000 VNĐ
        """
        
        print("--- 1. OCR TEXT ---")
        print(raw_ocr_text.strip())
        
        print("\n--- 2. EXTRACTION (Mock) ---")
        raw_data = mock_ocr_extractor(raw_ocr_text)
        print(raw_data)
        
        print("\n--- 3. NORMALIZE & VALIDATE ---")
        result = process_invoice(raw_data)
        print(result)
        
        # Kịch bản 2: OCR đọc đúng chữ, nhưng số liệu sai lệch (Tổng không khớp)
        print("\n--- KỊCH BẢN 2: SAI SỐ LIỆU (Data Correctness) ---")
        bad_data = mock_ocr_extractor(raw_ocr_text)
        bad_data["invoice_total"] = "200.000 VNĐ" # Sửa tổng thành 200k
        
        result_bad = process_invoice(bad_data)
        print("Input:", bad_data)
        print("Output:", result_bad)
    