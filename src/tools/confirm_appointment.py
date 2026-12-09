import sqlite3

from tools.lookup_service import DB_PATH


def check_appointment_status(appointment_id: str) -> bool:
    """Check the status of an appointment."""
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT status FROM appointments WHERE id = ?",
            (appointment_id,),
        ).fetchone()
        return row is not None and row[0] == "pending"

def confirm_appointment(appointment_id: str) -> dict:
    """Confirm an appointment by setting its status to 'confirmed'."""
    if not check_appointment_status(appointment_id):
        return {"status": "invalid", "reason": "appointment is not pending"}
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE appointments SET status = 'confirmed' WHERE id = ?",
            (appointment_id,),
        )
    return {"status": "confirmed"}