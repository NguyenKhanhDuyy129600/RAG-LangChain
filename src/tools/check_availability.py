import sqlite3
from datetime import date, datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"

SLOT_MINUTES = 30  # Appointment grid slot size in minutes.
WORK_START_MIN = 8 * 60  # Clinic opens at 08:00 (480 minutes after midnight).
WORK_END_MIN = 18 * 60  # Clinic closes at 18:00 (1080 minutes after midnight).
N_SLOTS = (WORK_END_MIN - WORK_START_MIN) // SLOT_MINUTES  # 20 slots per day.
SUNDAY_ISOWEEKDAY = 7


def get_service_duration(service_id: str) -> int | None:
    """Return the configured duration for a service.

    Args:
        service_id: Service identifier from the services table.

    Returns:
        Duration in minutes, or None when the service does not exist.
    """
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT duration_minutes FROM services WHERE service_id = ?",
            (service_id,),
        ).fetchone()
    return row[0] if row else None


def list_doctors() -> list[str]:
    """Return all doctor IDs from the doctors table."""
    with sqlite3.connect(DB_PATH) as conn:
        return [r[0] for r in conn.execute("SELECT doctor_id FROM doctors")]


def doctor_names() -> dict[str, str]:
    """Return a ``doctor_id -> full_name`` mapping from the doctors table."""
    with sqlite3.connect(DB_PATH) as conn:
        return {
            r[0]: r[1]
            for r in conn.execute("SELECT doctor_id, full_name FROM doctors")
        }


def _busy_cells(doctor_id: str, day: date) -> set[int]:
    """Return busy slot indexes for a doctor on a given day.

    Slot ``i`` covers ``[WORK_START_MIN + i * SLOT_MINUTES,
    WORK_START_MIN + (i + 1) * SLOT_MINUTES)`` minutes after midnight.
    An appointment ``[start, start + duration)`` occupies slot ``i`` when the
    two half-open intervals overlap.
    """
    day_str = day.strftime("%Y-%m-%d")

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT start_time, duration_minutes FROM appointments "
            "WHERE doctor_id = ? AND start_time LIKE ? "
            "AND status IN ('pending', 'confirmed')",
            (doctor_id, f"{day_str}%"),
        ).fetchall()

    busy: set[int] = set()
    for r in rows:
        appt_start = _minutes_of_day(r["start_time"])
        appt_end = appt_start + r["duration_minutes"]
        busy |= _slots_overlapping(appt_start, appt_end)
    return busy


def _minutes_of_day(dt_str: str) -> int:
    """Convert a datetime string to minutes after midnight.

    Accepts ``YYYY-MM-DD HH:MM[:SS]`` and ISO strings using ``T`` as the
    date/time separator.
    """
    hh, mm = map(int, dt_str[11:16].split(":"))
    return hh * 60 + mm


def _slots_overlapping(start_min: int, end_min: int) -> set[int]:
    """Return slot indexes covered by ``[start_min, end_min)``.

    The result is clamped to the valid range ``0..N_SLOTS-1``.
    """
    if end_min <= start_min:
        return set()
    first = max(0, (start_min - WORK_START_MIN) // SLOT_MINUTES)
    last = min(N_SLOTS - 1, (end_min - WORK_START_MIN - 1) // SLOT_MINUTES)
    return set(range(first, last + 1)) if first <= last else set()


def _free_starts(busy: set[int], cells_needed: int) -> list[str]:
    """Return ``HH:MM`` start times with enough consecutive free slots."""
    starts = []
    for i in range(N_SLOTS - cells_needed + 1):
        if all(j not in busy for j in range(i, i + cells_needed)):
            start_min = WORK_START_MIN + i * SLOT_MINUTES
            starts.append(f"{start_min // 60:02d}:{start_min % 60:02d}")
    return starts


def _day_open(d: date) -> str | None:
    """Return a rejection reason when the clinic is closed, else None."""
    if d < datetime.today().date():
        return "date in the past"
    if d.isoweekday() == SUNDAY_ISOWEEKDAY:
        return "clinic closed on Sunday"
    return None


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _resolve_service_id(service: str) -> str | None:
    """Resolve a free-text service name to a service_id.

    Uses lookup_service recall mode; prefers an exact (normalized)
    service-name match, otherwise takes the top candidate.
    """
    from tools.lookup_service import lookup_service

    result = lookup_service(service=service)
    if result.get("status") != "success":
        return None
    candidates = result.get("candidates") or []
    if not candidates:
        return None

    norm = _normalize(service)
    for c in candidates:
        if _normalize(c.get("service_name", "")) == norm:
            return c["service_id"]
    return candidates[0]["service_id"]


def check_availability(
    service_id: str = "",
    date: str = "",
    service: str = "",
    doctor: str = "",
) -> dict:
    """List bookable appointment slots on a given date.

    Working hours are Mon–Sat 08:00–18:00 on a 30-minute grid; Sundays
    are closed. Only free slots are returned — never information about
    other patients.

    Args:
        service_id: Exact service identifier. Optional when ``service``
            is given — the name is resolved internally.
        date: Target date in ``YYYY-MM-DD`` format.
        service: Free-text service name (e.g. "cạo vôi răng"). Used to
            resolve ``service_id`` when the exact ID is not known.
        doctor: Optional doctor ID. When empty, slots for all doctors
            are considered.

    When neither ``service_id`` nor ``service`` is given, the service
    duration is unknown, so slots are computed on the smallest unit —
    any free 30-minute cell counts as a slot. Pass a service when the
    customer intends to book, so duration-based filtering applies.

    Returns:
        ``{"status": "ok", "service_id": ..., "duration_minutes": ...,
        "availability": [{"doctor", "doctor_name", "start_times": [...]},
        ...]}`` on success — one entry per doctor that has free slots
        (``service_id``/``duration_minutes`` are null when no service
        was given), or ``{"status": "invalid", "reason": ...}`` when
        the request cannot be evaluated.
    """
    duration = None
    if service_id or service:
        if not service_id:
            service_id = _resolve_service_id(service)
            if service_id is None:
                return {"status": "invalid", "reason": "service not found"}
        duration = get_service_duration(service_id)
        if duration is None:
            return {"status": "invalid", "reason": "service not found"}

    try:
        d = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        return {"status": "invalid", "reason": "invalid date format"}

    reason = _day_open(d)
    if reason:
        return {"status": "invalid", "reason": reason}

    doctors = list_doctors()
    if doctor:
        if doctor not in doctors:
            return {"status": "invalid", "reason": "doctor not found"}
        doctors = [doctor]

    cells_needed = -(-duration // SLOT_MINUTES) if duration else 1

    names = doctor_names()
    availability = []
    for doc in doctors:
        busy = _busy_cells(doc, d)
        times = _free_starts(busy, cells_needed)
        if times:
            availability.append({
                "doctor": doc,
                "doctor_name": names.get(doc, doc),
                "start_times": times,
            })

    return {
        "status": "ok",
        "service_id": service_id or None,
        "duration_minutes": duration,
        "availability": availability,
    }
