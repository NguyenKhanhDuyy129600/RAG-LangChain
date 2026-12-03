"""Tạo bảng patients + appointments + nạp dữ liệu mẫu (MVP).

appointments — 8 cột đúng spec:
  id, patient_id, doctor_id, branch, service_id,
  start_time, duration_minutes, status
  - giờ trống = khung làm việc TRỪ các lịch status IN ('pending','confirmed')
  - phân quyền Customer: chỉ thấy/sửa appointment của patient_id mình
"""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "clinic.db"

NK = "NGUYEN_KIEM"      # 411 Nguyễn Kiệm
LHP = "LE_HONG_PHONG"   # 614 Lê Hồng Phong

DOC_NHAN = "NGUYEN_PHU_NHAN"    # Implant / phục hình / Veneer / tiểu phẫu
DOC_DU = "TRAN_THI_XUAN_DU"     # Tổng quát / phòng ngừa

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# ---------- patients ----------
c.execute("DROP TABLE IF EXISTS appointments")
c.execute("DROP TABLE IF EXISTS patients")
c.execute(
    """
    CREATE TABLE patients (
        patient_id TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        phone TEXT NOT NULL UNIQUE
    )
    """
)

PATIENTS = [
    ("PAT-001", "Trần Văn Bình", "0903555005"),
    ("PAT-002", "Ngô Thị Mai", "0903666006"),
    ("PAT-003", "Bùi Quốc Bảo", "0903777007"),
    ("PAT-004", "Hoàng Thị Cúc", "0903888008"),
    ("PAT-005", "Phan Văn Đức", "0903999009"),
    ("PAT-006", "Lý Thị Em", "0903111222"),
    ("PAT-007", "Dương Văn Phúc", "0903222333"),
    ("PAT-008", "Vũ Thị Hoa", "0903444004"),
    ("PAT-009", "Lê Văn Hùng", "0903111001"),
    ("PAT-010", "Mai Thị Hạnh", "0903444555"),
    ("PAT-011", "Tô Văn Khoa", "0903555666"),
    ("PAT-012", "Nguyễn Thị Oanh", "0903666777"),
    ("PAT-013", "Cao Văn Tài", "0903777888"),
    ("PAT-014", "Phùng Thị Vy", "0903888999"),
    ("PAT-015", "Võ Văn Nam", "0903999000"),
    ("PAT-016", "Đặng Thị Hồng", "0903111333"),
    ("PAT-017", "Bùi Văn Tùng", "0903222444"),
    ("PAT-018", "Trần Thị Kim", "0903333555"),
    ("PAT-019", "Lâm Văn Sơn", "0903444666"),
    ("PAT-020", "Đỗ Minh Quân", "0903333003"),
]
c.executemany(
    "INSERT INTO patients VALUES (?, ?, ?)", PATIENTS
)

# ---------- appointments ----------
c.execute(
    """
    CREATE TABLE appointments (
        id TEXT PRIMARY KEY,
        patient_id TEXT NOT NULL REFERENCES patients(patient_id),
        doctor_id TEXT
            CHECK (doctor_id IN ('NGUYEN_PHU_NHAN', 'TRAN_THI_XUAN_DU')
                   OR doctor_id IS NULL),
        branch TEXT NOT NULL
            CHECK (branch IN ('NGUYEN_KIEM', 'LE_HONG_PHONG')),
        service_id TEXT NOT NULL REFERENCES services(service_id),
        start_time TEXT NOT NULL,
        duration_minutes INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending'
            CHECK (status IN (
                'pending', 'confirmed', 'unreachable',
                'no_show', 'cancelled'
            ))
    )
    """
)
c.execute(
    "CREATE INDEX idx_appt_slot ON appointments (branch, doctor_id, start_time)"
)
c.execute("CREATE INDEX idx_appt_patient ON appointments (patient_id)")

# (id, patient, doctor, branch, service, start, duration_min, status)
SAMPLE = [
    # lịch sử
    ("APT-0001", "PAT-020", DOC_DU, NK, "DV_EXTRACT",
     "2026-11-18 10:30", 30, "no_show"),

    # chatbot → pending (QT-LT-17 mục 3)
    ("APT-1001", "PAT-001", DOC_DU, NK, "DV_CLEAN",
     "2026-12-03 09:00", 30, "pending"),
    ("APT-1002", "PAT-002", DOC_NHAN, LHP, "DV_VENEER",
     "2026-12-03 14:00", 120, "pending"),
    ("APT-1003", "PAT-003", DOC_NHAN, NK, "DV_ALIGNER",
     "2026-12-04 10:00", 90, "pending"),
    ("APT-1016", "PAT-016", DOC_DU, NK, "DV_CLEAN",
     "2026-12-12 15:30", 30, "pending"),
    ("APT-1018", "PAT-018", DOC_NHAN, LHP, "DV_VENEER",
     "2026-12-14 13:00", 120, "pending"),

    # kênh trực tiếp → confirmed
    ("APT-1004", "PAT-004", DOC_DU, NK, "DV_PEDIA",
     "2026-12-03 15:30", 30, "confirmed"),
    ("APT-1005", "PAT-005", DOC_DU, LHP, "DV_ROOT",
     "2026-12-04 09:30", 60, "confirmed"),
    ("APT-1006", "PAT-006", DOC_DU, NK, "DV_SEAL",
     "2026-12-05 08:30", 30, "confirmed"),
    ("APT-1007", "PAT-007", DOC_NHAN, LHP, "DV_CROWN",
     "2026-12-04 15:00", 60, "unreachable"),
    ("APT-1008", "PAT-008", DOC_NHAN, NK, "DV_WHITEN",
     "2026-12-06 14:00", 60, "cancelled"),
    ("APT-1009", "PAT-009", DOC_DU, LHP, "DV_CLEAN",
     "2026-12-06 09:30", 30, "confirmed"),
    ("APT-1010", "PAT-010", DOC_DU, LHP, "DV_GUM",
     "2026-12-05 14:00", 45, "confirmed"),
    ("APT-1011", "PAT-011", DOC_DU, NK, "DV_XRAY",
     "2026-12-06 10:30", 15, "confirmed"),
    ("APT-1012", "PAT-012", DOC_NHAN, NK, "DV_IMPLANT",
     "2026-12-08 09:00", 120, "confirmed"),
    ("APT-1013", "PAT-013", DOC_NHAN, LHP, "DV_BRACE",
     "2026-12-09 14:30", 60, "pending"),
    ("APT-1014", "PAT-014", DOC_DU, NK, "DV_CT",
     "2026-12-10 08:30", 30, "confirmed"),
    ("APT-1015", "PAT-015", DOC_DU, LHP, "DV_FILL",
     "2026-12-11 10:00", 30, "confirmed"),
    ("APT-1017", "PAT-017", DOC_DU, NK, "DV_EXTRACT",
     "2026-12-13 09:30", 30, "confirmed"),
    ("APT-1019", "PAT-019", DOC_DU, LHP, "DV_PEDIA",
     "2026-12-15 10:30", 30, "confirmed"),
]
c.executemany(
    "INSERT INTO appointments VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
    SAMPLE,
)

conn.commit()

for t in ("patients", "appointments"):
    n = c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t}: {n} rows")
print("appt status:", dict(c.execute(
    "SELECT status, COUNT(*) FROM appointments GROUP BY status").fetchall()))
conn.close()
