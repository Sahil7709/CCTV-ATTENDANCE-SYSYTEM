import datetime as dt

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from cctv_attendance.core.database import get_db
from cctv_attendance.modules.auth.dependencies import require_roles
from cctv_attendance.modules.leaves.schemas import (
    LeaveCreate,
    LeaveResponse,
    LeaveStatusUpdate,
)
from cctv_attendance.modules.leaves.service import (
    create_leave,
    delete_leave,
    list_leaves,
    update_leave_status,
)
from cctv_attendance.modules.users.models import Role, User

router = APIRouter(prefix="/leaves", tags=["leaves"])


@router.get("", response_model=list[LeaveResponse])
def get_leaves(
    date: dt.date | None = Query(default=None),
    employee_id: str | None = Query(default=None, max_length=36),
    limit: int = Query(default=200, ge=1, le=500),
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR, Role.VIEWER)),
    db: Session = Depends(get_db),
):
    return list_leaves(db, target_date=date, employee_id=employee_id, limit=limit)


@router.post("", response_model=LeaveResponse, status_code=status.HTTP_201_CREATED)
def add_leave(
    payload: LeaveCreate,
    actor: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    return create_leave(db, payload, actor)


@router.patch("/{leave_id}", response_model=LeaveResponse)
def patch_leave(
    leave_id: str,
    payload: LeaveStatusUpdate,
    actor: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    return update_leave_status(db, leave_id, payload, actor)


@router.delete("/{leave_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_leave(
    leave_id: str,
    actor: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    delete_leave(db, leave_id, actor)
