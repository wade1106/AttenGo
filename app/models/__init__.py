"""Database models."""
from app.models.company import Company, CompanyLineChannel
from app.models.user import User, UserRole
from app.models.attendance import (
    AttendanceLocation,
    AttendanceRecord,
    AttendanceEventType,
    AttendanceSource,
    ApprovalChain,
    ApprovalChainStep,
    ApprovalAction,
    ApproverType,
    LeaveRequest,
    LeaveApproval,
    LeaveType,
    LeaveStatus,
)
from app.models.knowledge import (
    KnowledgeDocument,
    KnowledgeChunk,
    FAQItem,
    DocumentType,
    DocumentStatus,
)

__all__ = [
    "Company",
    "CompanyLineChannel",
    "User",
    "UserRole",
    # Attendance
    "AttendanceLocation",
    "AttendanceRecord",
    "AttendanceEventType",
    "AttendanceSource",
    "ApprovalChain",
    "ApprovalChainStep",
    "ApprovalAction",
    "ApproverType",
    "LeaveRequest",
    "LeaveApproval",
    "LeaveType",
    "LeaveStatus",
    # Knowledge Base
    "KnowledgeDocument",
    "KnowledgeChunk",
    "FAQItem",
    "DocumentType",
    "DocumentStatus",
]
