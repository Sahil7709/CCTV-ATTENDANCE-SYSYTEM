import datetime as dt

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmployeeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    employee_code: str | None = Field(default=None, max_length=40)
    department: str | None = Field(default=None, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Employee name cannot be empty.")
        return cleaned

    @field_validator("employee_code", "department")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class EmployeeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    employee_code: str | None = Field(default=None, max_length=40)
    department: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_code: str | None
    name: str
    department: str | None
    is_active: bool
    embedding_samples: int = 0
    created_at: dt.datetime


class EnrollFileResult(BaseModel):
    file: str
    status: str


class EnrollResponse(BaseModel):
    employee_id: str
    name: str
    saved: int
    total_samples: int
    results: list[EnrollFileResult]
