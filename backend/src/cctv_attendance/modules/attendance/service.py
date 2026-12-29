import datetime as dt

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cctv_attendance.modules.attendance.models import Attendance
from cctv_attendance.modules.attendance.schemas import AttendanceResponse
from cctv_attendance.modules.employees.models import Employee


def get_attendance_by_date(db: Session, target_date: dt.date) -> list[AttendanceResponse]:
    stmt = (
        select(Attendance, Employee)
        .join(Employee, Attendance.employee_id == Employee.id)
        .where(Attendance.date == target_date)
        .order_by(Attendance.in_time.asc())
    )
    rows = db.execute(stmt).all()
    return [
        AttendanceResponse(
            id=record.id,
            employee_id=emp.id,
            employee_code=emp.employee_code,
            name=emp.name,
            department=emp.department,
            date=record.date,
            in_time=record.in_time,
            last_seen=record.last_seen,
        )
        for record, emp in rows
    ]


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
