"""Create the public SQLite services table (customer-facing service catalog)."""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "clinic.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS services (
        service_id TEXT PRIMARY KEY,
        category TEXT,
        service_name TEXT NOT NULL,
        unit TEXT,
        price_vnd INTEGER,
        duration_minutes INTEGER,
        description TEXT
    )
    """
)

sample_data = [
    (
        "DV_IMPLANT",
        "Phục hình",
        "Cấy ghép Implant",
        "Răng",
        15_000_000,
        120,
        "Trọn gói, bảo hành 10 năm",
    ),
    (
        "DV_WHITEN",
        "Thẩm mỹ",
        "Tẩy trắng răng",
        "Lần",
        2_500_000,
        60,
        "Công nghệ Laser, giảm 10% cho HS-SV",
    ),
    (
        "DV_BRACE",
        "Chỉnh nha",
        "Niềng răng mắc cài",
        "Ca",
        35_000_000,
        60,
        "Trọn gói 24 tháng",
    ),
    (
        "DV_CLEAN",
        "Tổng quát",
        "Cạo vôi răng",
        "Lần",
        300_000,
        30,
        "Siêu âm, lấy cao răng + đánh bóng",
    ),
    (
        "DV_FILL",
        "Tổng quát",
        "Trám răng sâu",
        "Răng",
        450_000,
        30,
        "Composite ánh sáng, bảo hành 12 tháng",
    ),
    (
        "DV_EXTRACT",
        "Phẫu thuật",
        "Nhổ răng khôn",
        "Răng",
        2_000_000,
        30,
        "Răng khôn mọc lệch, có thể cần tiểu phẫu",
    ),
    (
        "DV_ROOT",
        "Nội nha",
        "Điều trị tủy răng",
        "Răng",
        1_800_000,
        60,
        "Lấy tủy + trám bít ống tủy",
    ),
    (
        "DV_CROWN",
        "Phục hình",
        "Răng sứ Zirconia",
        "Răng",
        6_500_000,
        60,
        "Mão sứ không kim loại, bảo hành 5 năm",
    ),
    (
        "DV_ALIGNER",
        "Chỉnh nha",
        "Niềng răng trong suốt",
        "Ca",
        55_000_000,
        90,
        "Khay trong suốt, lịch tái khám 6–8 tuần/lần",
    ),
    (
        "DV_VENEER",
        "Thẩm mỹ",
        "Dán sứ Veneer",
        "Răng",
        8_000_000,
        120,
        "Mặt dán sứ mỏng, bảo tồn men răng",
    ),
    (
        "DV_PEDIA",
        "Nhi khoa",
        "Khám răng trẻ em",
        "Lần",
        200_000,
        30,
        "Khám + tư vấn vệ sinh răng miệng cho trẻ",
    ),
    (
        "DV_SEAL",
        "Nhi khoa",
        "Trám bít hố rãnh",
        "Răng",
        350_000,
        30,
        "Phòng sâu răng hàm cho trẻ",
    ),
    (
        "DV_XRAY",
        "Chẩn đoán",
        "Chụp X-quang răng",
        "Phim",
        150_000,
        15,
        "Phim quanh chóp kỹ thuật số",
    ),
    (
        "DV_CT",
        "Chẩn đoán",
        "Chụp CT Cone Beam",
        "Lần",
        800_000,
        30,
        "3D phục vụ implant / răng khôn",
    ),
    (
        "DV_GUM",
        "Nha chu",
        "Điều trị viêm nướu",
        "Lần",
        1_200_000,
        45,
        "Cạo vôi sâu + hướng dẫn chăm sóc tại nhà",
    ),
]

cursor.executemany(
    """
    INSERT OR REPLACE INTO services
        (service_id, category, service_name, unit, price_vnd, duration_minutes, description)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
    sample_data,
)

cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS table_metadata (
        table_name TEXT PRIMARY KEY,
        business_description TEXT,
        columns_description TEXT
    )
    """
)

metadata_data = [
    (
        "services",
        "Bảng này chứa danh mục dịch vụ nha khoa public cho khách hàng: mã, tên, nhóm (category), đơn vị tính, giá VNĐ và thời lượng khám.",
        "service_id: Mã dịch vụ; category: Nhóm dịch vụ; service_name: Tên; unit: Đơn vị; price_vnd: Giá VNĐ; duration_minutes: Thời lượng khám (phút); description: Mô tả ngắn",
    ),
]

cursor.executemany(
    "INSERT OR REPLACE INTO table_metadata VALUES (?, ?, ?)",
    metadata_data,
)

conn.commit()
conn.close()
print(f"Created database {DB_PATH}: services + table_metadata tables ready.")
