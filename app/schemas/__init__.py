"""Pydantic schemas."""
from app.schemas.company import (
    CompanyCreate, CompanyResponse, CompanyLineChannelCreate, CompanyLineChannelResponse
)
from app.schemas.user import UserCreate, UserResponse, UserUpdate, UserLogin, TokenResponse
from app.schemas.attendance import (
    AttendanceLocationCreate, AttendanceLocationResponse, AttendanceLocationUpdate,
    AttendanceRecordCreate, AttendanceRecordResponse,
    AttendanceCheckInRequest, AttendanceCheckInResponse, AttendanceQueryParams,
    ApprovalChainCreate, ApprovalChainResponse, ApprovalChainUpdate,
    ApprovalChainStepCreate, ApprovalChainStepResponse,
    LeaveRequestCreate, LeaveRequestResponse, LeaveRequestUpdate, LeaveRequestDetailResponse,
    LeaveApprovalCreate, LeaveApprovalResponse,
    LeaveQueryParams,
)
from app.schemas.knowledge import (
    KnowledgeDocumentCreate, KnowledgeDocumentResponse, KnowledgeChunkResponse,
    DocumentUploadResponse,
    FAQItemCreate, FAQItemUpdate, FAQItemResponse,
    RAGQueryRequest, RAGQueryResponse, RAGSource,
)

__all__ = [
    "CompanyCreate",
    "CompanyResponse",
    "CompanyLineChannelCreate",
    "CompanyLineChannelResponse",
    "UserCreate",
    "UserResponse",
    "UserUpdate",
    "UserLogin",
    "TokenResponse",
    # Attendance
    "AttendanceLocationCreate",
    "AttendanceLocationResponse",
    "AttendanceLocationUpdate",
    "AttendanceRecordCreate",
    "AttendanceRecordResponse",
    "AttendanceCheckInRequest",
    "AttendanceCheckInResponse",
    "AttendanceQueryParams",
    # Approval Chain
    "ApprovalChainCreate",
    "ApprovalChainResponse",
    "ApprovalChainUpdate",
    "ApprovalChainStepCreate",
    "ApprovalChainStepResponse",
    # Leave
    "LeaveRequestCreate",
    "LeaveRequestResponse",
    "LeaveRequestUpdate",
    "LeaveRequestDetailResponse",
    "LeaveApprovalCreate",
    "LeaveApprovalResponse",
    "LeaveQueryParams",
    # Knowledge Base
    "KnowledgeDocumentCreate",
    "KnowledgeDocumentResponse",
    "KnowledgeChunkResponse",
    "DocumentUploadResponse",
    "FAQItemCreate",
    "FAQItemUpdate",
    "FAQItemResponse",
    "RAGQueryRequest",
    "RAGQueryResponse",
    "RAGSource",
]
