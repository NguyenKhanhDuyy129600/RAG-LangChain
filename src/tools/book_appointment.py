import sqlite3
from datetime import datetime
from pathlib import Path

from tools import check_availability as avail

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"


def book_appointment(
    patient_phone: str,
    service_id: str,
    start_time: str,
    doctor: str = "",
) -> dict:
    """Dat lich hen -> status 'pending' (cho le tan xac nhan).

    patient_phone: SDT khach -> ghi thang vao patient_id.
    service_id: ma DV_XXX (da resolve tu lookup_service).
    start_time: 'YYYY-MM-DD HH:MM', phai o dau o luoi 30'.
    doctor: tuy chon — trong = tu gan bac si con trong dau tien.
    """
    # ---------- 1. validate input ----------
    try:
        dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
    except ValueError:
        return {"status": "invalid", "reason": "invalid start_time format"}

    day = dt.date()
    start_min = dt.hour * 60 + dt.minute

    reason = avail._day_open(day)          # qua khu / Chu nhat — dung chung
    if reason:
        return {"status": "invalid", "reason": reason}

    # cung ngay: gio da qua thi khong dat duoc
    now_min = datetime.now().hour * 60 + datetime.now().minute
    if day == datetime.today().date() and start_min <= now_min:
        return {"status": "invalid", "reason": "time already passed"}

    duration = avail.get_service_duration(service_id)
    if duration is None:
        return {"status": "invalid", "reason": "service not found"}

    # start_time phai o dau o luoi + nam trong gio lam viec
    if (start_min - avail.WORK_START_MIN) % avail.SLOT_MINUTES != 0:
        return {"status": "invalid", "reason": "start_time not on 30-min slot"}

    cells_needed = -(-duration // avail.SLOT_MINUTES)
    first_cell = (start_min - avail.WORK_START_MIN) // avail.SLOT_MINUTES
    if first_cell < 0 or first_cell + cells_needed > avail.N_SLOTS:
        return {"status": "invalid", "reason": "outside working hours"}

    # ---------- 2. chon bac si + re-check slot ----------
    doctors = avail.list_doctors()
    if doctor:
        if doctor not in doctors:
            return {"status": "invalid", "reason": "doctor not found"}
        doctors = [doctor]

    # re-check NGAY THOI DIEM GHI: slot co the vua bi nguoi khac dat
    assigned = None
    for doc in doctors:
        busy = avail._busy_cells(doc, day)
        if all(i not in busy for i in range(first_cell, first_cell + cells_needed)):
            assigned = doc
            break
    if assigned is None:
        return {"status": "slot_taken"}

    # ---------- 3. INSERT pending ----------
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT id FROM appointments ORDER BY id DESC LIMIT 1"
        ).fetchone()
        appt_id = f"APT-{int(row[0].split('-')[1]) + 1:04d}"

        conn.execute(
            "INSERT INTO appointments "
            "(id, patient_id, doctor_id, service_id, start_time, "
            " duration_minutes, status) VALUES (?, ?, ?, ?, ?, ?, 'pending')",
            (appt_id, patient_phone, assigned, service_id,
             start_time, duration),
        )
        conn.commit()

    return {
        "status": "booked",
        "appointment_id": appt_id,
        "doctor": assigned,
        "service_id": service_id,
        "start_time": start_time,
        "duration_minutes": duration,
    }
