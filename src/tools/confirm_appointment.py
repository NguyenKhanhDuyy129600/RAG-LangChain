import sqlite3

from tools.lookup_service import DB_PATH


def confirm_appointment(appointment_id: str) -> dict:
    """Confirm an appointment by transitioning its status from 'pending'
    to 'confirmed'.

    Only call this when the receptionist explicitly asks to confirm a
    specific appointment, and only with an appointment_id obtained from
    lookup_appointment. Appointments not in 'pending' status are
    rejected.

    Args:
        appointment_id: ID of the appointment to confirm (e.g. 'APT-0001').

    Returns:
        ``{"status": "confirmed", "appointment": {...}}`` on success with
        the appointment summary for the bot to report back; or
        ``{"status": "invalid", "reason": ...}`` otherwise.
    """
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT a.id, a.start_time, a.status, p.full_name, p.phone, "
            "s.service_name "
            "FROM appointments a "
            "LEFT JOIN patients p ON a.patient_id = p.patient_id "
            "LEFT JOIN services s ON a.service_id = s.service_id "
            "WHERE a.id = ?",
            (appointment_id,),
        ).fetchone()

        if row is None:
            return {"status": "invalid", "reason": "appointment not found"}
        if row["status"] != "pending":
            return {
                "status": "invalid",
                "reason": f"appointment status is '{row['status']}', not pending",
            }

        conn.execute(
            "UPDATE appointments SET status = 'confirmed' WHERE id = ? "
            "AND status = 'pending'",
            (appointment_id,),
        )
        conn.commit()

    return {
        "status": "confirmed",
        "appointment": {
            "appointment_id": row["id"],
            "patient_name": row["full_name"],
            "phone": row["phone"],
            "service_name": row["service_name"],
            "start_time": row["start_time"],
        },
    }
