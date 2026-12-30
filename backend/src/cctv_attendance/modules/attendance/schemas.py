import datetime as dt

from pydantic import BaseModel


class AttendanceEventResponse(BaseModel):
    id: int
    event_time: dt.datetime
    camera_name: str | None
    event_type: str


class AttendanceResponse(BaseModel):
    id: int | None
    employee_id: str
    employee_code: str | None
    name: str
    department: str | None
    date: dt.date
    in_time: dt.datetime | None
    last_seen: dt.datetime | None
    duration_minutes: int
    event_count: int
    status: str
    remarks: list[str]
    permission_note: str | None = None
