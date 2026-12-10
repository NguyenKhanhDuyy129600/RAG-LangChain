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
    """Book a new appointment, always inserted with status 'pending'
    for the receptionist to confirm separately.

    Args:
        patient_phone: Customer phone number, stored directly in patient_id.
        service_id: Service code (e.g. 'DV-001'), must be resolved
            beforehand via lookup_service.
        start_time: Start time as 'YYYY-MM-DD HH:MM', must align with
            the head of a 30-minute slot inside working hours.
        doctor: Doctor ID (optional). Empty = auto-assign the first
            doctor who is free for that slot.

    Only call this after check_availability has offered slots; start_time
    must be one of those offered slots.

    Returns:
        {"status": "booked", ...} on success;
        {"status": "slot_taken"} if the slot was just booked by someone else;
        {"status": "invalid", "reason": ...} on invalid input.
    """
    # Step 1 — Validate all input before touching the DB.
    # start_time must match 'YYYY-MM-DD HH:MM' exactly.
    try:
        dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
    except ValueError:
        return {"status": "invalid", "reason": "invalid start_time format"}

    day = dt.date()
    start_min = dt.hour * 60 + dt.minute

    # Reject past dates and non-working days (Mon–Sat; closed Sunday).
    reason = avail._day_open(day)
    if reason:
        return {"status": "invalid", "reason": reason}

    # On the same day, a time that has already passed cannot be booked.
    now_min = datetime.now().hour * 60 + datetime.now().minute
    if day == datetime.today().date() and start_min <= now_min:
        return {"status": "invalid", "reason": "time already passed"}

    # service_id must exist in the services table (also fetches duration).
    duration = avail.get_service_duration(service_id)
    if duration is None:
        return {"status": "invalid", "reason": "service not found"}

    # start_time must sit on a 30-minute grid boundary, and the whole
    # duration (rounded up to whole slots) must fit inside 08:00–18:00.
    if (start_min - avail.WORK_START_MIN) % avail.SLOT_MINUTES != 0:
        return {"status": "invalid", "reason": "start_time not on 30-min slot"}

    cells_needed = -(-duration // avail.SLOT_MINUTES)
    first_cell = (start_min - avail.WORK_START_MIN) // avail.SLOT_MINUTES
    if first_cell < 0 or first_cell + cells_needed > avail.N_SLOTS:
        return {"status": "invalid", "reason": "outside working hours"}

    # Step 2 — Pick a doctor and re-check the slot RIGHT BEFORE writing.
    # This check is mandatory: between the moment the customer saw free
    # slots (check_availability) and the INSERT, someone else may have
    # booked that slot already (race condition).
    doctors = avail.list_doctors()
    if doctor:
        if doctor not in doctors:
            return {"status": "invalid", "reason": "doctor not found"}
        doctors = [doctor]

    assigned = None
    for doc in doctors:
        busy = avail._busy_cells(doc, day)
        if all(i not in busy for i in range(first_cell, first_cell + cells_needed)):
            assigned = doc
            break
    if assigned is None:
        return {"status": "slot_taken"}

    # Step 3 — INSERT with status 'pending'.
    # Every new booking stays 'pending' even when the receptionist books
    # on behalf of a customer: confirmation is a separate, deliberate
    # action (confirm_appointment).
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
