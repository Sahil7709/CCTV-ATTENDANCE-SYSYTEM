import datetime as dt
import enum
import uuid

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from cctv_attendance.core.database import Base


class LeaveType(enum.StrEnum):
    CASUAL = "CASUAL"
    SICK = "SICK"
    MEDICAL_EMERGENCY = "MEDICAL_EMERGENCY"
    UNPAID = "UNPAID"
    HALF_DAY = "HALF_DAY"
    EARLY_EXIT_PERMISSION = "EARLY_EXIT_PERMISSION"
    LATE_ARRIVAL_PERMISSION = "LATE_ARRIVAL_PERMISSION"


class LeaveStatus(enum.StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    employee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    leave_type: Mapped[LeaveType] = mapped_column(
        Enum(LeaveType, name="leave_type", native_enum=False),
        nullable=False,
    )
    start_date: Mapped[dt.date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[dt.date] = mapped_column(Date, nullable=False, index=True)
    permitted_time: Mapped[str | None] = mapped_column(String(5), nullable=True)
    status: Mapped[LeaveStatus] = mapped_column(
        Enum(LeaveStatus, name="leave_status", native_enum=False),
        default=LeaveStatus.APPROVED,
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=False),
        default=dt.datetime.now,
        nullable=False,
    )
    decided_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=False),
        nullable=True,
    )
