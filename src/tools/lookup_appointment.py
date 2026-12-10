import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"


VALID_STATUSES = {"pending", "confirmed", "unreachable", "no_show", "cancelled"}


def lookup_appointment(
    date: str = "",
    date_to: str = "",
    doctor_id: str = "",
    status: str = "",
    patient_name: str = "",
    phone: str = "",
) -> dict:
    """Query existing appointments with optional filters (receptionist use).

    Args:
        date: Start of the date range, ``YYYY-MM-DD``. Alone it matches
            that single day; combined with ``date_to`` it bounds a range.
        date_to: End of the date range, ``YYYY-MM-DD`` (inclusive). Only
            meaningful together with ``date`` — use for "tuần sau",
            "tháng này" style queries.
        doctor_id: Exact doctor identifier — one of the IDs in the
            doctors table (e.g. ``NGUYEN_PHU_NHAN``). Do not invent one;
            check_availability returns valid IDs.
        status: Exact appointment status — one of ``pending``,
            ``confirmed``, ``cancelled``, ``no_show``, ``unreachable``.
            Use ``pending`` to list appointments awaiting confirmation.
            Leave empty to include every status.
        patient_name: Partial match against the patient's full name.
        phone: Partial match against the patient's phone number.

    Returns:
        ``{"status": "ok", "appointments": [...]}`` — rows joined with
        patient name/phone and service name, ordered by ``start_time``;
        or ``{"status": "invalid", "reason": ...}`` for bad filters.
    """
    with sqlite3.connect(DB_PATH) as conn:
        if doctor_id:
            row = conn.execute(
                "SELECT doctor_id FROM doctors WHERE doctor_id = ?",
                (doctor_id,),
            ).fetchone()
            if row is None:
                valid = [
                    r[0]
                    for r in conn.execute("SELECT doctor_id FROM doctors")
                ]
                return {
                    "status": "invalid",
                    "reason": "doctor not found",
                    "valid_doctor_ids": valid,
                }
        if status and status not in VALID_STATUSES:
            return {
                "status": "invalid",
                "reason": "invalid status",
                "valid_statuses": sorted(VALID_STATUSES),
            }

    conditions = []
    params = []

    if date and date_to:
        try:
            end = datetime.strptime(date_to, "%Y-%m-%d").date() + timedelta(days=1)
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return {"status": "invalid", "reason": "invalid date format"}
        conditions.append("a.start_time >= ? AND a.start_time < ?")
        params.extend([f"{date} 00:00", end.strftime("%Y-%m-%d") + " 00:00"])
    elif date:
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
        "SELECT a.*, p.full_name, p.phone, s.service_name, s.category "
        "FROM appointments a "
        "LEFT JOIN patients p ON a.patient_id = p.patient_id "
        "LEFT JOIN services s ON a.service_id = s.service_id"
    )
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY a.start_time"

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        return {
            "status": "ok",
            "appointments": [dict(r) for r in rows],
        }


if __name__ == "__main__":
    print("--- pending appointments ---")
    result = lookup_appointment(status="pending")
    print(len(result))
