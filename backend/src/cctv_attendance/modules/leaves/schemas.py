import datetime as dt
import re

from pydantic import BaseModel, Field, field_validator, model_validator

from cctv_attendance.modules.leaves.models import LeaveStatus, LeaveType

_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class LeaveCreate(BaseModel):
    employee_id: str = Field(min_length=1, max_length=36)
    leave_type: LeaveType
    start_date: dt.date
    end_date: dt.date
    permitted_time: str | None = Field(default=None, max_length=5)
    reason: str | None = Field(default=None, max_length=500)
    status: LeaveStatus = LeaveStatus.APPROVED

    @field_validator("permitted_time")
    @classmethod
    def validate_time(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not _HHMM_RE.fullmatch(cleaned):
            raise ValueError("permitted_time must be in 24-hour HH:MM format.")
        return cleaned

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date cannot be before start_date.")
        return self


class LeaveStatusUpdate(BaseModel):
    status: LeaveStatus


class LeaveResponse(BaseModel):
    id: str
    employee_id: str
    employee_name: str
    employee_code: str | None
    leave_type: LeaveType
    start_date: dt.date
    end_date: dt.date
    permitted_time: str | None
    status: LeaveStatus
    reason: str | None
    approved_by_email: str | None
    created_at: dt.datetime
    decided_at: dt.datetime | None
