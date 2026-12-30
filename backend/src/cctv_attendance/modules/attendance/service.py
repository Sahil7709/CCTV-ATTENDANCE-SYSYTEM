import csv
import datetime as dt
import io

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cctv_attendance.core.config import Settings, load_settings
from cctv_attendance.modules.attendance.models import Attendance, AttendanceEvent
from cctv_attendance.modules.attendance.schemas import (
    AttendanceEventResponse,
    AttendanceResponse,
)
from cctv_attendance.modules.employees.models import Employee
from cctv_attendance.modules.leaves.models import LeaveRequest, LeaveStatus, LeaveType

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_FULL_DAY_LEAVE_TYPES = {LeaveType.CASUAL, LeaveType.SICK, LeaveType.UNPAID}


def _sanitize_csv_cell(value: str | None) -> str:
    """Neutralize spreadsheet formula injection in CSV exports."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(_FORMULA_PREFIXES):
        return f"'{text}"
    return text


def _parse_hhmm(raw: str, fallback: dt.time) -> dt.time:
    try:
        h_str, m_str = raw.split(":", 1)
        return dt.time(int(h_str), int(m_str))
    except (ValueError, TypeError):
        return fallback


def _evaluate_employee_day(
    *,
    emp: Employee,
    record: Attendance | None,
    events: list[AttendanceEvent],
    leaves: list[LeaveRequest],
    target_date: dt.date,
    settings: Settings,
    now_dt: dt.datetime,
) -> AttendanceResponse:
    office_start = _parse_hhmm(settings.office_start_time, dt.time(10, 0))
    office_end = _parse_hhmm(settings.office_end_time, dt.time(19, 0))
    lunch_end = _parse_hhmm(settings.lunch_end_time, dt.time(13, 45))
    tea_end = _parse_hhmm(settings.tea_end_time, dt.time(16, 15))

    late_cutoff = dt.datetime.combine(target_date, office_start) + dt.timedelta(
        minutes=settings.late_grace_minutes
    )
    lunch_cutoff = dt.datetime.combine(target_date, lunch_end) + dt.timedelta(
        minutes=settings.lunch_grace_minutes
    )
    lunch_window_end = lunch_cutoff + dt.timedelta(minutes=60)
    tea_cutoff = dt.datetime.combine(target_date, tea_end)
    tea_window_end = tea_cutoff + dt.timedelta(minutes=45)
    shift_end_dt = dt.datetime.combine(target_date, office_end)

    leave_types = {lv.leave_type for lv in leaves}
    notes = [lv.reason for lv in leaves if lv.reason]
    permission_note = "; ".join(notes) if notes else None

    remarks: list[str] = []
    duration_min = 0

    if record is not None:
        duration_min = int(max(0.0, (record.last_seen - record.in_time).total_seconds()) // 60)

    # Check approved full-day/emergency/half-day leave priority first.
    if LeaveType.MEDICAL_EMERGENCY in leave_types:
        status_label = "MEDICAL_EMERGENCY"
    elif leave_types & _FULL_DAY_LEAVE_TYPES:
        status_label = "ON_LEAVE"
    elif record is None:
        if LeaveType.HALF_DAY in leave_types:
            status_label = "HALF_DAY"
        elif target_date == now_dt.date() and now_dt <= late_cutoff:
            status_label = "NOT_ARRIVED"
        else:
            status_label = "ABSENT"
    else:
        if LeaveType.HALF_DAY in leave_types:
            status_label = "HALF_DAY"
        elif record.in_time > late_cutoff:
            if LeaveType.LATE_ARRIVAL_PERMISSION in leave_types:
                status_label = "LATE_APPROVED"
            else:
                status_label = "LATE"
        else:
            status_label = "ON_TIME"

        # Break return remarks apply ONLY if a re-entry event occurred after lunch/tea cutoff.
        # Employees eating lunch inside the office won't trigger false remarks.
        re_entries = events[1:] if len(events) > 1 else []
        for ev in re_entries:
            if lunch_cutoff < ev.event_time <= lunch_window_end and "LATE_LUNCH" not in remarks:
                remarks.append("LATE_LUNCH")
            if tea_cutoff < ev.event_time <= tea_window_end and "LATE_TEA" not in remarks:
                remarks.append("LATE_TEA")

        shift_finished = target_date < now_dt.date() or (
            target_date == now_dt.date() and now_dt >= shift_end_dt
        )
        if shift_finished and record.last_seen < shift_end_dt:
            if LeaveType.EARLY_EXIT_PERMISSION in leave_types:
                remarks.append("EARLY_EXIT_APPROVED")
            else:
                remarks.append("EARLY_EXIT")

    return AttendanceResponse(
        id=record.id if record else None,
        employee_id=emp.id,
        employee_code=emp.employee_code,
        name=emp.name,
        department=emp.department,
        date=target_date,
        in_time=record.in_time if record else None,
        last_seen=record.last_seen if record else None,
        duration_minutes=duration_min,
        event_count=len(events),
        status=status_label,
        remarks=remarks,
        permission_note=permission_note,
    )


def get_attendance_by_date(
    db: Session,
    target_date: dt.date,
    *,
    now_dt: dt.datetime | None = None,
) -> list[AttendanceResponse]:
    settings = load_settings()
    current_dt = now_dt or dt.datetime.now()

    employees = list(
        db.execute(
            select(Employee).where(Employee.is_active.is_(True)).order_by(Employee.name.asc())
        )
        .scalars()
        .all()
    )
    records_by_emp = {
        rec.employee_id: rec
        for rec in db.execute(select(Attendance).where(Attendance.date == target_date))
        .scalars()
        .all()
    }
    events_by_emp: dict[str, list[AttendanceEvent]] = {}
    for ev in (
        db.execute(
            select(AttendanceEvent)
            .where(AttendanceEvent.date == target_date)
            .order_by(AttendanceEvent.event_time.asc())
        )
        .scalars()
        .all()
    ):
        events_by_emp.setdefault(ev.employee_id, []).append(ev)

    leaves_by_emp: dict[str, list[LeaveRequest]] = {}
    for lv in (
        db.execute(
            select(LeaveRequest).where(
                LeaveRequest.status == LeaveStatus.APPROVED,
                LeaveRequest.start_date <= target_date,
                LeaveRequest.end_date >= target_date,
            )
        )
        .scalars()
        .all()
    ):
        leaves_by_emp.setdefault(lv.employee_id, []).append(lv)

    results = [
        _evaluate_employee_day(
            emp=emp,
            record=records_by_emp.get(emp.id),
            events=events_by_emp.get(emp.id, []),
            leaves=leaves_by_emp.get(emp.id, []),
            target_date=target_date,
            settings=settings,
            now_dt=current_dt,
        )
        for emp in employees
    ]
    # Keep seen employees ordered by earliest in_time first, then non-arrived/leave by name.
    results.sort(key=lambda r: (r.in_time is None, r.in_time or dt.datetime.max, r.name.lower()))
    return results


def get_employee_events(
    db: Session,
    employee_id: str,
    target_date: dt.date,
) -> list[AttendanceEventResponse]:
    rows = (
        db.execute(
            select(AttendanceEvent)
            .where(
                AttendanceEvent.employee_id == employee_id,
                AttendanceEvent.date == target_date,
            )
            .order_by(AttendanceEvent.event_time.asc())
        )
        .scalars()
        .all()
    )
    return [
        AttendanceEventResponse(
            id=ev.id,
            event_time=ev.event_time,
            camera_name=ev.camera_name,
            event_type=ev.event_type,
        )
        for ev in rows
    ]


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
            "Sightings",
            "Status",
            "Remarks",
            "Permission / Note",
        ]
    )
    for r in records:
        writer.writerow(
            [
                r.date.isoformat(),
                _sanitize_csv_cell(r.employee_code),
                _sanitize_csv_cell(r.name),
                _sanitize_csv_cell(r.department),
                r.in_time.strftime("%H:%M:%S") if r.in_time else "",
                r.last_seen.strftime("%H:%M:%S") if r.last_seen else "",
                str(r.duration_minutes),
                str(r.event_count),
                r.status,
                _sanitize_csv_cell(", ".join(r.remarks)),
                _sanitize_csv_cell(r.permission_note),
            ]
        )
    return buf.getvalue()


def mark_seen_by_employee_id(
    db: Session,
    employee_id: str,
    seen_at: dt.datetime | None = None,
    camera_name: str | None = None,
) -> Attendance | None:
    """Record a confirmed sighting and append a gap-filtered attendance_events row."""
    emp = db.execute(select(Employee).where(Employee.id == employee_id)).scalar_one_or_none()
    if emp is None or not emp.is_active:
        return None

    settings = load_settings()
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
        except IntegrityError:
            record = db.execute(stmt).scalar_one()
            if timestamp < record.in_time:
                record.in_time = timestamp
            if timestamp > record.last_seen:
                record.last_seen = timestamp
            db.flush()
    else:
        if timestamp < record.in_time:
            record.in_time = timestamp
        if timestamp > record.last_seen:
            record.last_seen = timestamp
        db.flush()

    # Log a gap-filtered sighting event (ignores rapid frames within EVENT_GAP_MINUTES).
    last_event = db.execute(
        select(AttendanceEvent)
        .where(
            AttendanceEvent.employee_id == emp.id,
            AttendanceEvent.date == target_date,
        )
        .order_by(AttendanceEvent.event_time.desc())
        .limit(1)
    ).scalar_one_or_none()

    min_gap = dt.timedelta(minutes=max(1, settings.event_gap_minutes))
    if last_event is None or (timestamp - last_event.event_time) >= min_gap:
        event_type = "FIRST_IN" if last_event is None else "SEEN"
        db.add(
            AttendanceEvent(
                employee_id=emp.id,
                date=target_date,
                event_time=timestamp,
                camera_name=camera_name[:80] if camera_name else None,
                event_type=event_type,
            )
        )
        db.flush()

    return record
