import sqlite3
from datetime import datetime
from pathlib import Path

from tools import check_availability as avail

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"

RESCHEDULABLE = {"pending", "confirmed"}


def reschedule_appointment(
    appointment_id: str,
    start_time: str,
    doctor: str = "",
) -> dict:
    """Move an existing appointment to a new date/time (receptionist use).

    Keeps the same patient and service; optionally changes the doctor.
    The new slot is re-validated against working hours and existing
    bookings — the appointment's own current slot is excluded from the
    busy check so moving within the same slot family works.

    Args:
        appointment_id: ID of the appointment to move, obtained from
            lookup_appointment — do not invent one.
        start_time: New start time as 'YYYY-MM-DD HH:MM', on the
            30-minute grid inside working hours. Must be a slot that
            check_availability would offer.
        doctor: Optional doctor ID for the new slot. Empty = keep the
            appointment's current doctor.

    Returns:
        ``{"status": "rescheduled", ...}`` with old/new times on success,
        or ``{"status": "invalid"/"slot_taken", "reason": ...}``.
    """
    # Step 1 — Load the appointment and validate it can be moved.
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT id, patient_id, doctor_id, service_id, start_time, "
            "duration_minutes, status FROM appointments WHERE id = ?",
            (appointment_id,),
        ).fetchone()

    if row is None:
        return {"status": "invalid", "reason": "appointment not found"}
    if row["status"] not in RESCHEDULABLE:
        return {
            "status": "invalid",
            "reason": f"appointment status is '{row['status']}', cannot reschedule",
        }

    old_doctor = row["doctor_id"]
    old_start = row["start_time"]
    duration = row["duration_minutes"]
    target_doctor = doctor or old_doctor

    # Step 2 — Validate the new start_time (same rules as book_appointment).
    try:
        dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
    except ValueError:
        return {"status": "invalid", "reason": "invalid start_time format"}

    day = dt.date()
    start_min = dt.hour * 60 + dt.minute

    reason = avail._day_open(day)
    if reason:
        return {"status": "invalid", "reason": reason}

    now_min = datetime.now().hour * 60 + datetime.now().minute
    if day == datetime.today().date() and start_min <= now_min:
        return {"status": "invalid", "reason": "time already passed"}

    if (start_min - avail.WORK_START_MIN) % avail.SLOT_MINUTES != 0:
        return {"status": "invalid", "reason": "start_time not on 30-min slot"}

    cells_needed = -(-duration // avail.SLOT_MINUTES)
    first_cell = (start_min - avail.WORK_START_MIN) // avail.SLOT_MINUTES
    if first_cell < 0 or first_cell + cells_needed > avail.N_SLOTS:
        return {"status": "invalid", "reason": "outside working hours"}

    # Step 3 — Check the new slot is free, excluding THIS appointment's
    # own cells when it stays with the same doctor on the same day.
    doctors = avail.list_doctors()
    if target_doctor not in doctors:
        return {"status": "invalid", "reason": "doctor not found"}

    busy = avail._busy_cells(target_doctor, day)

    old_dt = datetime.strptime(old_start, "%Y-%m-%d %H:%M")
    if target_doctor == old_doctor and old_dt.date() == day:
        old_min = old_dt.hour * 60 + old_dt.minute
        old_first = (old_min - avail.WORK_START_MIN) // avail.SLOT_MINUTES
        old_cells = -(-duration // avail.SLOT_MINUTES)
        if 0 <= old_first < avail.N_SLOTS:
            for i in range(old_first, min(old_first + old_cells, avail.N_SLOTS)):
                busy.discard(i)

    if any(i in busy for i in range(first_cell, first_cell + cells_needed)):
        return {"status": "slot_taken"}

    # Step 4 — UPDATE inside a write transaction.
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE appointments SET doctor_id = ?, start_time = ? "
            "WHERE id = ?",
            (target_doctor, start_time, appointment_id),
        )
        conn.commit()

    return {
        "status": "rescheduled",
        "appointment_id": appointment_id,
        "previous_start_time": old_start,
        "new_start_time": start_time,
        "doctor": target_doctor,
        "duration_minutes": duration,
    }
