import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"


def lookup_appointment(
    date: str = "",
    doctor_id: str = "",
    status: str = "",
    patient_name: str = "",
    phone: str = "",
) -> list[dict]:
    """Query existing appointments with optional filters (receptionist use).

    Args:
        date: Date prefix matched against ``appointments.start_time``
            (``YYYY-MM-DD``).
        doctor_id: Exact doctor identifier.
        status: Exact appointment status — one of ``pending``,
            ``confirmed``, ``cancelled``, ``no_show``, ``unreachable``.
            Use ``pending`` to list appointments awaiting confirmation.
        patient_name: Partial match against the patient's full name.
        phone: Partial match against the patient's phone number.

    Returns:
        Appointment rows joined with patient name and phone, ordered by
        ``start_time``.
    """
    conditions = []
    params = []

    if date:
        conditions.append("a.start_time LIKE ?")
        params.append(f"{date}%")

    if doctor_id:
        conditions.append("a.doctor_id = ?")
        params.append(doctor_id)

    if status:
        conditions.append("a.status = ?")
        params.append(status)

    if patient_name:
        conditions.append("p.full_name LIKE ?")
        params.append(f"%{patient_name}%")

    if phone:
        conditions.append("p.phone LIKE ?")
        params.append(f"%{phone}%")

    sql = (
        "SELECT a.*, p.full_name, p.phone "
        "FROM appointments a "
        "LEFT JOIN patients p ON a.patient_id = p.patient_id"
    )
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY a.start_time"

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        result = []
        for r in rows:
            result.append(dict(r))
        return result


if __name__ == "__main__":
    print("--- pending appointments ---")
    result = lookup_appointment(status="pending")
    print(len(result))
