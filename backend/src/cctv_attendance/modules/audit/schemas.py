import datetime as dt

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: int
    actor_user_id: str | None
    actor_email: str | None
    action: str
    resource_type: str
    resource_id: str | None
    details: str | None
    created_at: dt.datetime
