"""Alias header markdown → cột SQL. Thêm bảng mới chỉ cần thêm key vào đây."""

SQL_SCHEMA = {
    "services": {
        "columns": {
            "service_id": ["Mã", "Mã dịch vụ", "ID"],
            "service_name": ["Tên dịch vụ", "Tên"],
            "unit": ["Đơn vị", "ĐVT"],
            "price_vnd": ["Giá (đ)", "Giá", "Đơn giá"],
            "description": ["Ghi chú", "Mô tả"]
        },
        "core": ["service_id", "service_name", "price_vnd"] # Chỉ cần 3 cột này
    }
}