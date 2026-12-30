import csv
import datetime as dt
import io

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cctv_attendance.core.config import load_settings
from cctv_attendance.modules.attendance.models import Attendance
from cctv_attendance.modules.attendance.schemas import AttendanceResponse
from cctv_attendance.modules.employees.models import Employee

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_cell(value: str | None) -> str:
    """Neutralize spreadsheet formula injection in CSV exports."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(_FORMULA_PREFIXES):
        return f"'{text}"
    return text


def _compute_status(in_time: dt.datetime, start_hhmm: str, grace_minutes: int) -> str:
    try:
        hour_str, minute_str = start_hhmm.split(":", 1)
        start_time = dt.time(int(hour_str), int(minute_str))
    except (ValueError, TypeError):
        start_time = dt.time(9, 30)
    cutoff = dt.datetime.combine(in_time.date(), start_time) + dt.timedelta(minutes=grace_minutes)
    return "LATE" if in_time > cutoff else "ON_TIME"


def get_attendance_by_date(db: Session, target_date: dt.date) -> list[AttendanceResponse]:
    settings = load_settings()
    stmt = (
        select(Attendance, Employee)
        .join(Employee, Attendance.employee_id == Employee.id)
        .where(Attendance.date == target_date)
        .order_by(Attendance.in_time.asc())
    )
    rows = db.execute(stmt).all()
    results: list[AttendanceResponse] = []
    for record, emp in rows:
        duration_sec = max(0.0, (record.last_seen - record.in_time).total_seconds())
        results.append(
            AttendanceResponse(
                id=record.id,
                employee_id=emp.id,
                employee_code=emp.employee_code,
                name=emp.name,
                department=emp.department,
                date=record.date,
                in_time=record.in_time,
                last_seen=record.last_seen,
                duration_minutes=int(duration_sec // 60),
                status=_compute_status(
                    record.in_time,
                    settings.office_start_time,
                    settings.late_grace_minutes,
                ),
            )
        )
    return results


def build_attendance_csv(records: list[AttendanceResponse]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Date",
            "Employee Code",
            "Name",
            "Department",
            "In Time",
            "Last Seen",
            "Duration (min)",
            "Status",
        ]
    )
    for r in records:
        writer.writerow(
            [
                r.date.isoformat(),
                _sanitize_csv_cell(r.employee_code),
                _sanitize_csv_cell(r.name),
                _sanitize_csv_cell(r.department),
                r.in_time.strftime("%H:%M:%S"),
                r.last_seen.strftime("%H:%M:%S"),
                str(r.duration_minutes),
                r.status,
            ]
        )
    return buf.getvalue()


def mark_seen_by_employee_id(
    db: Session,
    employee_id: str,
    seen_at: dt.datetime | None = None,
) -> Attendance | None:
    """Record a confirmed sighting for an active employee ID (concurrency-safe)."""
    emp = db.execute(select(Employee).where(Employee.id == employee_id)).scalar_one_or_none()
    if emp is None or not emp.is_active:
        return None

    timestamp = seen_at or dt.datetime.now()
    target_date = timestamp.date()
    stmt = select(Attendance).where(
        Attendance.employee_id == emp.id,
        Attendance.date == target_date,
    )
    record = db.execute(stmt).scalar_one_or_none()

    if record is None:
        try:
            with db.begin_nested():
                record = Attendance(
                    employee_id=emp.id,
                    date=target_date,
                    in_time=timestamp,
                    last_seen=timestamp,
                )
                db.add(record)
                db.flush()
                return record
        except IntegrityError:
            record = db.execute(stmt).scalar_one()

    if timestamp < record.in_time:
        record.in_time = timestamp
    if timestamp > record.last_seen:
        record.last_seen = timestamp
    db.flush()
    return record
