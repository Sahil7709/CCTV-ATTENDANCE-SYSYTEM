from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cctv_attendance.core.database import get_db
from cctv_attendance.modules.audit.models import AuditLog
from cctv_attendance.modules.auth.dependencies import require_roles
from cctv_attendance.modules.users.models import Role, User

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", status_code=status.HTTP_200_OK)
def list_audit_logs(
    limit: int = 100,
    _admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    safe_limit = max(1, min(limit, 500))
    rows = db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(safe_limit)
    ).scalars().all()
    return [
        {
            "id": r.id,
            "actor_user_id": r.actor_user_id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "details": r.details,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
