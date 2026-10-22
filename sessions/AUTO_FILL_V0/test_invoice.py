import pytest
from invoice import validate_invoice, normalize_vnd, process_invoice

# --- TEST HÀM NORMALIZE_VND ---

def test_normalize_standard():
    assert normalize_vnd("100.000 VNĐ") == 100000

def test_normalize_negative():
    assert normalize_vnd("-50,000 đ") == -50000

def test_normalize_invalid():
    assert normalize_vnd("hello") is None

# --- TEST HÀM VALIDATE_INVOICE ---

def test_validate_happy_path():
    # Data sạch, số khớp hoàn toàn
    invoice = {
        "lines": [{"qty": 2, "unit_price": 50000, "line_total": 100000}],
        "invoice_total": 100000
    }
    result = validate_invoice(invoice)
    assert result["status"] == "ok"
    assert len(result["errors"]) == 0

def test_validate_tolerance():
    # Lệch đúng 1 đồng -> Phải pass (vì tolerance = 1)
    invoice = {
        "lines": [{"qty": 2, "unit_price": 50000, "line_total": 100001}],
        "invoice_total": 100001
    }
    result = validate_invoice(invoice)
    assert result["status"] == "ok"

def test_validate_invalid_total():
    # Lệch nhiều -> Phải báo lỗi
    invoice = {
        "lines": [{"qty": 2, "unit_price": 50000, "line_total": 999999}],
        "invoice_total": 999999
    }
    result = validate_invoice(invoice)
    assert result["status"] == "needs_review"
    assert result["errors"][0]["reason"] == "invalid_total"

# --- TEST HÀM PROCESS_INVOICE ---

def test_process_invoice_happy_path():
    raw = {
        "lines": [{"qty": "2", "unit_price": "50.000 VNĐ", "line_total": "100.000"}],
        "invoice_total": "100.000"
    }
    result = process_invoice(raw)
    assert result["status"] == "ok"

def test_process_invoice_bad_ocr():
    # Cố tình để "hello" xem hệ thống có chặn được không
    raw = {
        "lines": [{"qty": "2", "unit_price": "hello", "line_total": "100.000"}],
        "invoice_total": "100.000"
    }
    result = process_invoice(raw)
    assert result["status"] == "needs_review"
    assert result["errors"][0]["reason"] ==  "Input should be a valid integer"

def test_validate_multi_lines_one_wrong():
        invoice = {
            "lines": [
                {"qty": 2, "unit_price": 50000, "line_total": 100000}, # Đúng
                {"qty": 3, "unit_price": 30000, "line_total": 99999}   # Sai
            ],
            "invoice_total": 199999
        }
        result = validate_invoice(invoice)
        assert result["status"] == "needs_review"
        assert result["errors"][0]["reason"] == "invalid_total"
        assert result == {
            "status": "needs_review", 
            "errors": [
                {"line": 2, "field": "line_total", "reason": "invalid_total"}
            ]
        }

def test_validate_invoice_total_mismatch():
    invoice = {
        "lines": [
            {"qty": 2, "unit_price": 50000, "line_total": 100000}, # Đúng
            {"qty": 3, "unit_price": 30000, "line_total": 90000} 
        ],
        "invoice_total": 199999
    }
    result = validate_invoice(invoice)
    assert result == {
        "status": "needs_review",
        "errors": [
            {"line": None, "field": "invoice_total", "reason": "invalid_invoice_total"}
        ]
    }
    