import datetime as dt

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from cctv_attendance.core.database import get_db
from cctv_attendance.modules.attendance.schemas import (
    AttendanceEventResponse,
    AttendanceResponse,
)
from cctv_attendance.modules.attendance.service import (
    build_attendance_csv,
    get_attendance_by_date,
    get_employee_events,
)
from cctv_attendance.modules.auth.dependencies import require_roles
from cctv_attendance.modules.users.models import Role, User

router = APIRouter(prefix="/attendance", tags=["attendance"])


@router.get("/today", response_model=list[AttendanceResponse])
def attendance_today(
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR, Role.VIEWER)),
    db: Session = Depends(get_db),
):
    return get_attendance_by_date(db, dt.date.today())


@router.get("", response_model=list[AttendanceResponse])
def attendance_by_date(
    date: dt.date = Query(...),
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR, Role.VIEWER)),
    db: Session = Depends(get_db),
):
    return get_attendance_by_date(db, date)


@router.get("/events/{employee_id}", response_model=list[AttendanceEventResponse])
def employee_events(
    employee_id: str,
    date: dt.date = Query(...),
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR, Role.VIEWER)),
    db: Session = Depends(get_db),
):
    return get_employee_events(db, employee_id, date)


@router.get("/export")
def export_attendance_csv(
    date: dt.date = Query(...),
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    records = get_attendance_by_date(db, date)
    csv_body = build_attendance_csv(records)
    filename = f"attendance-{date.isoformat()}.csv"
    return Response(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
