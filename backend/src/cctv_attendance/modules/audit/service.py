from sqlalchemy.orm import Session

from cctv_attendance.modules.audit.models import AuditLog


def log_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    actor_user_id: str | None = None,
    resource_id: str | None = None,
    details: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details[:1000] if details else None,
    )
    db.add(entry)
    db.flush()
    return entry
