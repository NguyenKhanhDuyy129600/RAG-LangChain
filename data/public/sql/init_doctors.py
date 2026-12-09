"""Create the doctors table: doctor roster."""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "clinic.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("DROP TABLE IF EXISTS doctors")
cursor.execute(
    """
    CREATE TABLE doctors (
        doctor_id TEXT PRIMARY KEY,
        full_name TEXT
    )
    """
)

sample_data = [
    ("NGUYEN_PHU_NHAN",  "BS Nguyễn Phú Nhân"),
    ("TRAN_THI_XUAN_DU", "BS Trần Thị Xuân Dụ"),
]

cursor.executemany(
    "INSERT OR REPLACE INTO doctors (doctor_id, full_name) VALUES (?, ?)",
    sample_data,
)

conn.commit()
conn.close()
print(f"Created doctors table in {DB_PATH}")
