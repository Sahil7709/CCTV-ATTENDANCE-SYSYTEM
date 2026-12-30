from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cctv_attendance.core.database import get_db
from cctv_attendance.modules.audit.models import AuditLog
from cctv_attendance.modules.audit.schemas import AuditLogResponse
from cctv_attendance.modules.auth.dependencies import require_roles
from cctv_attendance.modules.users.models import Role, User

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=list[AuditLogResponse], status_code=status.HTTP_200_OK)
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    action: str | None = Query(default=None, max_length=80),
    _admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    stmt = (
        select(AuditLog, User.email)
        .outerjoin(User, AuditLog.actor_user_id == User.id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    )
    if action and action.strip():
        stmt = stmt.where(AuditLog.action == action.strip())
    rows = db.execute(stmt).all()
    return [
        AuditLogResponse(
            id=entry.id,
            actor_user_id=entry.actor_user_id,
            actor_email=actor_email,
            action=entry.action,
            resource_type=entry.resource_type,
            resource_id=entry.resource_id,
            details=entry.details,
            created_at=entry.created_at,
        )
        for entry, actor_email in rows
    ]
