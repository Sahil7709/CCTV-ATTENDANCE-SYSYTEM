import datetime as dt

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cctv_attendance.modules.audit.service import log_event
from cctv_attendance.modules.employees.models import Employee
from cctv_attendance.modules.employees.service import get_employee_or_404
from cctv_attendance.modules.leaves.models import LeaveRequest, LeaveStatus
from cctv_attendance.modules.leaves.schemas import (
    LeaveCreate,
    LeaveResponse,
    LeaveStatusUpdate,
)
from cctv_attendance.modules.users.models import User


def _to_response(
    req: LeaveRequest,
    emp: Employee,
    approver_email: str | None,
) -> LeaveResponse:
    return LeaveResponse(
        id=req.id,
        employee_id=emp.id,
        employee_name=emp.name,
        employee_code=emp.employee_code,
        leave_type=req.leave_type,
        start_date=req.start_date,
        end_date=req.end_date,
        permitted_time=req.permitted_time,
        status=req.status,
        reason=req.reason,
        approved_by_email=approver_email,
        created_at=req.created_at,
        decided_at=req.decided_at,
    )


def list_leaves(
    db: Session,
    *,
    target_date: dt.date | None = None,
    employee_id: str | None = None,
    limit: int = 200,
) -> list[LeaveResponse]:
    stmt = (
        select(LeaveRequest, Employee, User.email)
        .join(Employee, LeaveRequest.employee_id == Employee.id)
        .outerjoin(User, LeaveRequest.approved_by_user_id == User.id)
        .order_by(LeaveRequest.start_date.desc(), LeaveRequest.created_at.desc())
        .limit(limit)
    )
    if target_date is not None:
        stmt = stmt.where(
            LeaveRequest.start_date <= target_date,
            LeaveRequest.end_date >= target_date,
        )
    if employee_id:
        stmt = stmt.where(LeaveRequest.employee_id == employee_id)

    rows = db.execute(stmt).all()
    return [_to_response(req, emp, email) for req, emp, email in rows]


def create_leave(db: Session, payload: LeaveCreate, actor: User) -> LeaveResponse:
    emp = get_employee_or_404(db, payload.employee_id)
    now = dt.datetime.now()
    decided = payload.status in {LeaveStatus.APPROVED, LeaveStatus.REJECTED}

    req = LeaveRequest(
        employee_id=emp.id,
        leave_type=payload.leave_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        permitted_time=payload.permitted_time,
        status=payload.status,
        reason=payload.reason,
        approved_by_user_id=actor.id if decided else None,
        decided_at=now if decided else None,
    )
    db.add(req)
    db.flush()
    log_event(
        db,
        actor_user_id=actor.id,
        action="leave.create",
        resource_type="leave_request",
        resource_id=req.id,
        details=(
            f"employee={emp.name} type={req.leave_type.value} "
            f"range={req.start_date}..{req.end_date} status={req.status.value}"
        ),
    )
    return _to_response(req, emp, actor.email if decided else None)


def update_leave_status(
    db: Session,
    leave_id: str,
    payload: LeaveStatusUpdate,
    actor: User,
) -> LeaveResponse:
    row = db.execute(
        select(LeaveRequest, Employee)
        .join(Employee, LeaveRequest.employee_id == Employee.id)
        .where(LeaveRequest.id == leave_id)
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leave or permission record not found.",
        )
    req, emp = row
    req.status = payload.status
    req.approved_by_user_id = actor.id
    req.decided_at = dt.datetime.now()
    db.flush()
    log_event(
        db,
        actor_user_id=actor.id,
        action="leave.update_status",
        resource_type="leave_request",
        resource_id=req.id,
        details=f"employee={emp.name} type={req.leave_type.value} status={req.status.value}",
    )
    return _to_response(req, emp, actor.email)


def delete_leave(db: Session, leave_id: str, actor: User) -> None:
    req = db.execute(select(LeaveRequest).where(LeaveRequest.id == leave_id)).scalar_one_or_none()
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leave or permission record not found.",
        )
    log_event(
        db,
        actor_user_id=actor.id,
        action="leave.delete",
        resource_type="leave_request",
        resource_id=req.id,
        details=f"type={req.leave_type.value} range={req.start_date}..{req.end_date}",
    )
    db.delete(req)
    db.flush()
