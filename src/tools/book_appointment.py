import re
import sqlite3
from datetime import datetime
from pathlib import Path

import phonenumbers
from phonenumbers import PhoneNumberFormat

from tools import check_availability as avail

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"


def _normalize_vn_phone(phone: str) -> str | None:
    """Normalize a Vietnamese phone number to digits-only ``0xxxxxxxxx``.

    Uses ``phonenumbers`` (libphonenumber) so landlines and mobile
    numbers in any common format (``+84``, spaces, dashes) are handled.
    Returns None when the number is not a valid VN number.
    """
    try:
        num = phonenumbers.parse(phone, "VN")
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_valid_number(num):
        return None
    national = phonenumbers.format_number(num, PhoneNumberFormat.NATIONAL)
    return re.sub(r"\D", "", national)


def _find_or_create_patient(full_name: str, phone: str) -> str:
    """Return the patient_id for ``phone``, creating the patient row when new.

    ``patients.phone`` is UNIQUE, so an existing phone reuses its
    patient_id — repeat bookings by the same customer stay linked.
    """
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT patient_id FROM patients WHERE phone = ?", (phone,)
        ).fetchone()
        if row:
            return row[0]

        row = conn.execute(
            "SELECT patient_id FROM patients ORDER BY patient_id DESC LIMIT 1"
        ).fetchone()
        next_num = int(row[0].split("-")[1]) + 1 if row else 1
        patient_id = f"PAT-{next_num:03d}"

        conn.execute(
            "INSERT INTO patients (patient_id, full_name, phone) VALUES (?, ?, ?)",
            (patient_id, full_name, phone),
        )
        conn.commit()
        return patient_id


def book_appointment(
    patient_name: str,
    patient_phone: str,
    service_id: str,
    start_time: str,
    doctor: str = "",
) -> dict:
    """Book a new appointment, always inserted with status 'pending'
    for the receptionist to confirm separately.

    Args:
        patient_name: Customer full name, stored in the patients table.
        patient_phone: Customer phone number (Vietnamese mobile, e.g.
            ``0901234567``); used to find or create the patient record.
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
    if not patient_name.strip():
        return {"status": "invalid", "reason": "missing patient_name"}

    phone = _normalize_vn_phone(patient_phone)
    if phone is None:
        return {"status": "invalid", "reason": "invalid patient_phone"}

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

    # Step 3 — Resolve/create the patient, then INSERT with 'pending'.
    # patients.phone is UNIQUE: a known phone reuses its patient_id so
    # repeat bookings stay linked to the same customer record.
    patient_id = _find_or_create_patient(patient_name.strip(), phone)

    # Every new booking stays 'pending' even when the receptionist books
    # on behalf of a customer: confirmation is a separate, deliberate
    # action (confirm_appointment).
    #
    # BEGIN IMMEDIATE serializes concurrent writers: the slot re-check
    # and the INSERT happen under the same write lock, so two bookings
    # racing for one slot cannot both pass — the loser sees slot_taken.
    conn = sqlite3.connect(DB_PATH, isolation_level=None)
    try:
        conn.execute("BEGIN IMMEDIATE")

        busy = avail._busy_cells(assigned, day)
        if any(i in busy for i in range(first_cell, first_cell + cells_needed)):
            conn.execute("ROLLBACK")
            return {"status": "slot_taken"}

        row = conn.execute(
            "SELECT id FROM appointments ORDER BY id DESC LIMIT 1"
        ).fetchone()
        appt_id = f"APT-{int(row[0].split('-')[1]) + 1:04d}"

        conn.execute(
            "INSERT INTO appointments "
            "(id, patient_id, doctor_id, service_id, start_time, "
            " duration_minutes, status) VALUES (?, ?, ?, ?, ?, ?, 'pending')",
            (appt_id, patient_id, assigned, service_id,
             start_time, duration),
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()

    return {
        "status": "booked",
        "appointment_id": appt_id,
        "patient_id": patient_id,
        "doctor": assigned,
        "service_id": service_id,
        "start_time": start_time,
        "duration_minutes": duration,
    }
