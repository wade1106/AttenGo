"""Attendance schemas."""
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field

from app.models.attendance import (
    AttendanceEventType, AttendanceSource,
    LeaveType, LeaveStatus, ApprovalAction, ApproverType
)


# ==================== Attendance Location Schemas ====================

class AttendanceLocationBase(BaseModel):
    """Base attendance location schema."""
    name: str
    lat: Decimal = Field(..., ge=-90, le=90)
    lng: Decimal = Field(..., ge=-180, le=180)
    radius_meters: int = Field(default=100, gt=0)


class AttendanceLocationCreate(AttendanceLocationBase):
    """Create attendance location schema."""
    user_id: Optional[int] = None


class AttendanceLocationUpdate(BaseModel):
    """Update attendance location schema."""
    name: Optional[str] = None
    lat: Optional[Decimal] = Field(None, ge=-90, le=90)
    lng: Optional[Decimal] = Field(None, ge=-180, le=180)
    radius_meters: Optional[int] = Field(None, gt=0)
    is_active: Optional[bool] = None


class AttendanceLocationResponse(AttendanceLocationBase):
    """Attendance location response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    user_id: Optional[int]
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ==================== Attendance Record Schemas ====================

class AttendanceRecordBase(BaseModel):
    """Base attendance record schema."""
    event_type: AttendanceEventType
    lat: Optional[Decimal] = Field(None, ge=-90, le=90)
    lng: Optional[Decimal] = Field(None, ge=-180, le=180)
    note: Optional[str] = None


class AttendanceRecordCreate(AttendanceRecordBase):
    """Create attendance record schema."""
    source: AttendanceSource = AttendanceSource.LIFF


class UserBriefResponse(BaseModel):
    """Brief user info embedded in records."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class AttendanceRecordResponse(AttendanceRecordBase):
    """Attendance record response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    user_id: int
    user: Optional[UserBriefResponse] = None
    source: AttendanceSource
    is_valid_location: Optional[bool]
    location_id: Optional[int]
    recorded_at: datetime
    created_at: datetime


class AttendanceCheckInRequest(BaseModel):
    """Check-in request from LIFF."""
    event_type: AttendanceEventType
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    liff_token: str
    note: Optional[str] = None


class AttendanceCheckInResponse(BaseModel):
    """Check-in response."""
    success: bool
    message: str
    record: Optional[AttendanceRecordResponse] = None
    is_valid_location: bool


class AttendanceQueryParams(BaseModel):
    """Query parameters for attendance records."""
    user_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    event_type: Optional[AttendanceEventType] = None


# ==================== Approval Chain Schemas ====================

class ApprovalChainStepBase(BaseModel):
    """Base approval chain step schema."""
    step_order: int = Field(..., ge=1)
    approver_type: ApproverType
    approver_user_id: Optional[int] = None
    approver_role: Optional[str] = None


class ApprovalChainStepCreate(ApprovalChainStepBase):
    """Create approval chain step schema."""
    pass


class ApprovalChainStepResponse(ApprovalChainStepBase):
    """Approval chain step response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int


class ApprovalChainBase(BaseModel):
    """Base approval chain schema."""
    name: str


class ApprovalChainCreate(ApprovalChainBase):
    """Create approval chain schema."""
    steps: List[ApprovalChainStepCreate]


class ApprovalChainUpdate(BaseModel):
    """Update approval chain schema."""
    name: Optional[str] = None
    is_active: Optional[bool] = None
    steps: Optional[List["ApprovalChainStepCreate"]] = None


class ApprovalChainResponse(ApprovalChainBase):
    """Approval chain response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    is_active: bool
    steps: List[ApprovalChainStepResponse]
    created_at: datetime
    updated_at: datetime


# ==================== Leave Request Schemas ====================

class LeaveRequestBase(BaseModel):
    """Base leave request schema."""
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: Optional[str] = None


class LeaveRequestCreate(LeaveRequestBase):
    """Create leave request schema."""
    pass


class LeaveRequestUpdate(BaseModel):
    """Update leave request schema."""
    status: Optional[LeaveStatus] = None


class LeaveRequestResponse(LeaveRequestBase):
    """Leave request response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    user_id: int
    chain_id: Optional[int]
    current_step: int
    status: LeaveStatus
    created_at: datetime
    updated_at: datetime


class LeaveRequestDetailResponse(LeaveRequestResponse):
    """Detailed leave request with approvals."""
    approvals: List["LeaveApprovalResponse"]


class LeaveApprovalBase(BaseModel):
    """Base leave approval schema."""
    step_order: int
    action: ApprovalAction
    comment: Optional[str] = None


class LeaveApprovalCreate(LeaveApprovalBase):
    """Create leave approval schema."""
    leave_request_id: int


class LeaveApprovalResponse(LeaveApprovalBase):
    """Leave approval response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    leave_request_id: int
    approver_id: int
    approver_name: Optional[str] = None
    created_at: datetime


class LeaveApprovalActionRequest(BaseModel):
    """Request body for approving/rejecting a leave request via Admin Portal."""
    action: ApprovalAction
    comment: Optional[str] = None


class LeaveQueryParams(BaseModel):
    """Query parameters for leave requests."""
    user_id: Optional[int] = None
    status: Optional[LeaveStatus] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


# Update forward references
LeaveRequestDetailResponse.model_rebuild()