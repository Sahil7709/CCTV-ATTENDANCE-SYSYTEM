import datetime as dt

from pydantic import BaseModel


class AttendanceResponse(BaseModel):
    id: int
    employee_id: str
    employee_code: str | None
    name: str
    department: str | None
    date: dt.date
    in_time: dt.datetime
    last_seen: dt.datetime
    duration_minutes: int
    status: str
