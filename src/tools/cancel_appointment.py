import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"

CANCELLABLE = {"pending", "confirmed"}


def cancel_appointment(appointment_id: str) -> dict:
    """Cancel an existing appointment (receptionist use).

    Sets ``status='cancelled'`` for appointments in ``pending`` or
    ``confirmed`` state. Already-cancelled, no-show, or unreachable
    appointments are rejected.

    Args:
        appointment_id: ID of the appointment to cancel (e.g. 'APT-0001'),
            obtained from lookup_appointment — do not invent one.

    Returns:
        ``{"status": "cancelled", ...}`` with the appointment summary on
        success, or ``{"status": "invalid", "reason": ...}`` otherwise.
    """
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT a.id, a.patient_id, a.doctor_id, a.service_id, "
            "a.start_time, a.status, p.full_name, p.phone, s.service_name "
            "FROM appointments a "
            "LEFT JOIN patients p ON a.patient_id = p.patient_id "
            "LEFT JOIN services s ON a.service_id = s.service_id "
            "WHERE a.id = ?",
            (appointment_id,),
        ).fetchone()

        if row is None:
            return {"status": "invalid", "reason": "appointment not found"}
        if row["status"] not in CANCELLABLE:
            return {
                "status": "invalid",
                "reason": f"appointment status is '{row['status']}', cannot cancel",
            }

        conn.execute(
            "UPDATE appointments SET status = 'cancelled' WHERE id = ?",
            (appointment_id,),
        )
        conn.commit()

    return {
        "status": "cancelled",
        "appointment_id": appointment_id,
        "patient_name": row["full_name"],
        "phone": row["phone"],
        "service_name": row["service_name"],
        "previous_start_time": row["start_time"],
    }
