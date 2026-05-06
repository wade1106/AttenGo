"""Attendance models."""
from datetime import datetime, date
from decimal import Decimal
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, Optional, List

from sqlalchemy import String, ForeignKey, DateTime, Enum, Integer, Boolean, Text, Numeric, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.user import User


class AttendanceEventType(str, PyEnum):
    """Attendance event types."""
    CHECK_IN = "CHECK_IN"
    WORK_LEAVE = "WORK_LEAVE"
    WORK_RETURN = "WORK_RETURN"
    CHECK_OUT = "CHECK_OUT"


class AttendanceSource(str, PyEnum):
    """Attendance record source."""
    LIFF = "LIFF"
    WEB = "WEB"


class LeaveType(str, PyEnum):
    """Leave request types."""
    ANNUAL = "ANNUAL"
    SICK = "SICK"
    PERSONAL = "PERSONAL"
    OTHER = "OTHER"


class LeaveStatus(str, PyEnum):
    """Leave request status."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ApprovalAction(str, PyEnum):
    """Approval action types."""
    APPROVE = "APPROVE"
    REJECT = "REJECT"


class ApproverType(str, PyEnum):
    """Approver type in approval chain."""
    SPECIFIC_USER = "SPECIFIC_USER"
    ROLE = "ROLE"


class AttendanceLocation(Base):
    """Geofence location for attendance check-in."""

    __tablename__ = "attendance_locations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    lat: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False)
    lng: Mapped[Decimal] = mapped_column(Numeric(11, 8), nullable=False)
    radius_meters: Mapped[int] = mapped_column(Integer, default=100)

    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    company: Mapped["Company"] = relationship("Company")
    user: Mapped[Optional["User"]] = relationship("User")


class AttendanceRecord(Base):
    """Attendance check-in/check-out record."""

    __tablename__ = "attendance_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    event_type: Mapped[AttendanceEventType] = mapped_column(
        Enum(AttendanceEventType), nullable=False
    )
    source: Mapped[AttendanceSource] = mapped_column(
        Enum(AttendanceSource), nullable=False
    )

    lat: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 8), nullable=True)
    lng: Mapped[Optional[Decimal]] = mapped_column(Numeric(11, 8), nullable=True)
    is_valid_location: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    location_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("attendance_locations.id"), nullable=True
    )

    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    company: Mapped["Company"] = relationship("Company")
    user: Mapped["User"] = relationship("User")
    location: Mapped[Optional["AttendanceLocation"]] = relationship("AttendanceLocation")


class ApprovalChain(Base):
    """Approval chain for leave requests."""

    __tablename__ = "approval_chains"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    company: Mapped["Company"] = relationship("Company")
    steps: Mapped[List["ApprovalChainStep"]] = relationship(
        "ApprovalChainStep",
        back_populates="chain",
        order_by="ApprovalChainStep.step_order"
    )


class ApprovalChainStep(Base):
    """Single step in an approval chain."""

    __tablename__ = "approval_chain_steps"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    chain_id: Mapped[int] = mapped_column(
        ForeignKey("approval_chains.id", ondelete="CASCADE"), nullable=False
    )

    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    approver_type: Mapped[ApproverType] = mapped_column(
        Enum(ApproverType), nullable=False
    )
    approver_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    approver_role: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    chain: Mapped["ApprovalChain"] = relationship("ApprovalChain", back_populates="steps")


class LeaveRequest(Base):
    """Leave request from employee."""

    __tablename__ = "leave_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    chain_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("approval_chains.id"), nullable=True
    )

    leave_type: Mapped[LeaveType] = mapped_column(Enum(LeaveType), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    current_step: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[LeaveStatus] = mapped_column(Enum(LeaveStatus), default=LeaveStatus.PENDING)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    company: Mapped["Company"] = relationship("Company")
    user: Mapped["User"] = relationship("User")
    chain: Mapped[Optional["ApprovalChain"]] = relationship("ApprovalChain")
    approvals: Mapped[List["LeaveApproval"]] = relationship(
        "LeaveApproval",
        back_populates="leave_request",
        order_by="LeaveApproval.step_order"
    )


class LeaveApproval(Base):
    """Approval record for a leave request step."""

    __tablename__ = "leave_approvals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    leave_request_id: Mapped[int] = mapped_column(
        ForeignKey("leave_requests.id", ondelete="CASCADE"), nullable=False
    )

    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    approver_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    action: Mapped[ApprovalAction] = mapped_column(Enum(ApprovalAction), nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    leave_request: Mapped["LeaveRequest"] = relationship("LeaveRequest", back_populates="approvals")
    approver: Mapped["User"] = relationship("User")
