import datetime as dt

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from cctv_attendance.core.database import get_db
from cctv_attendance.modules.attendance.schemas import AttendanceResponse
from cctv_attendance.modules.attendance.service import get_attendance_by_date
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
