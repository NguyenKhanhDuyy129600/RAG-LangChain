"""Alias mapping from markdown table headers to SQL column names."""

SQL_SCHEMA = {
    "services": {
        "columns": {
            "service_id": ["Mã", "Mã dịch vụ", "ID"],
            "service_name": ["Tên dịch vụ", "Tên"],
            "unit": ["Đơn vị", "ĐVT"],
            "price_vnd": ["Giá (đ)", "Giá", "Đơn giá"],
            "description": ["Ghi chú", "Mô tả"]
        },
        # Only these core columns are required for a SQL route match.
        "core": ["service_id", "service_name", "price_vnd"]
    }
}
