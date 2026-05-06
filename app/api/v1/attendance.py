"""Attendance API endpoints."""
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, get_current_user
from app.models.attendance import (
    AttendanceEventType, AttendanceSource, AttendanceLocation,
    LeaveType, LeaveStatus, ApprovalAction,
    ApprovalChain, ApprovalChainStep, ApproverType,
)
from app.models.user import User
from app.schemas.attendance import (
    AttendanceLocationCreate, AttendanceLocationResponse, AttendanceLocationUpdate,
    AttendanceRecordResponse, AttendanceCheckInRequest, AttendanceCheckInResponse,
    AttendanceQueryParams,
    ApprovalChainCreate, ApprovalChainResponse, ApprovalChainUpdate,
    LeaveRequestCreate, LeaveRequestResponse, LeaveRequestDetailResponse, LeaveQueryParams,
    LeaveApprovalCreate, LeaveApprovalResponse, LeaveApprovalActionRequest,
)
from app.repositories.attendance_repository import AttendanceRepository
from app.repositories.user_repository import UserRepository
from app.services.attendance_service import AttendanceService, LeaveService

router = APIRouter()


# ============ Check-in Endpoints ============

@router.post("/check-in", response_model=AttendanceCheckInResponse)
async def check_in(
    request: AttendanceCheckInRequest,
    db: Session = Depends(get_db_session),
):
    """Record attendance check-in from LIFF."""
    # Verify LIFF token
    attendance_service = AttendanceService(db)
    line_user_id = await attendance_service.verify_liff_token(request.liff_token)

    if not line_user_id:
        return AttendanceCheckInResponse(
            success=False,
            message="LIFF token 驗證失敗",
            record=None,
            is_valid_location=False
        )

    # Find user by LINE User ID
    # Note: This requires company_id context from LIFF URL params or session
    # For now, we'll look up across all companies (in production, scope by company)
    user_repo = UserRepository(db)
    # TODO: Get company_id from LIFF context or session
    # For now, this endpoint needs to be called with company context
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Check-in with LIFF requires company context. Use /check-in/{company_id} endpoint."
    )


@router.post("/check-in/{company_id}", response_model=AttendanceCheckInResponse)
async def check_in_with_company(
    company_id: int,
    request: AttendanceCheckInRequest,
    db: Session = Depends(get_db_session),
):
    """Record attendance check-in with company context."""
    attendance_service = AttendanceService(db)

    # Verify LIFF token
    line_user_id = await attendance_service.verify_liff_token(request.liff_token)
    if not line_user_id:
        return AttendanceCheckInResponse(
            success=False,
            message="LIFF token 驗證失敗，請重新開啟頁面",
            record=None,
            is_valid_location=False
        )

    # Find user
    user_repo = UserRepository(db)
    user = user_repo.get_by_line_user_id(company_id, line_user_id)

    if not user:
        return AttendanceCheckInResponse(
            success=False,
            message="請聯絡管理者完成帳號設定",
            record=None,
            is_valid_location=False
        )

    # Create check-in record
    record, is_valid = attendance_service.create_check_in(
        company_id=company_id,
        user_id=user.id,
        event_type=request.event_type,
        lat=request.lat,
        lng=request.lng,
        source=AttendanceSource.LIFF,
        note=request.note
    )

    # Determine message
    if is_valid:
        message = f"{request.event_type.value} 打卡成功！"
    else:
        message = f"{request.event_type.value} 打卡記錄已儲存，但位置不在允許範圍內"

    return AttendanceCheckInResponse(
        success=True,
        message=message,
        record=AttendanceRecordResponse.model_validate(record),
        is_valid_location=is_valid
    )


@router.get("/status/{company_id}")
async def get_attendance_status(
    company_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Get current attendance status for user."""
    attendance_service = AttendanceService(db)

    # Get last event and valid next events
    last_event = attendance_service.get_last_event_type(current_user.id)
    next_events = attendance_service.get_next_event_types(current_user.id)

    return {
        "last_event": last_event.value if last_event else None,
        "next_events": [e.value for e in next_events],
        "can_check_in": len(next_events) > 0
    }


# ============ Location Management Endpoints ============

@router.get("/locations", response_model=List[AttendanceLocationResponse])
def list_locations(
    user_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """List attendance locations."""
    attendance_repo = AttendanceRepository(db)

    # Check permissions
    if current_user.role.value == "employee" and user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Permission denied")

    locations = attendance_repo.list_locations_by_company(
        current_user.company_id,
        user_id if current_user.role.value == "admin" else current_user.id
    )
    return locations


@router.post("/locations", response_model=AttendanceLocationResponse)
def create_location(
    location: AttendanceLocationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Create new attendance location (admin only)."""
    if current_user.role.value not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Admin or manager required")

    from app.models.attendance import AttendanceLocation

    new_location = AttendanceLocation(
        company_id=current_user.company_id,
        user_id=location.user_id,
        name=location.name,
        lat=location.lat,
        lng=location.lng,
        radius_meters=location.radius_meters
    )

    attendance_repo = AttendanceRepository(db)
    return attendance_repo.create_location(new_location)


# ============ Records Endpoints ============

@router.get("/records", response_model=List[AttendanceRecordResponse])
def list_records(
    user_id: Optional[int] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    event_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """List attendance records."""
    attendance_repo = AttendanceRepository(db)

    # Filter by role
    target_user_id = user_id
    if current_user.role.value == "employee":
        target_user_id = current_user.id
    elif current_user.role.value == "manager":
        # Manager can only see their department (simplified - add department filter)
        if user_id and user_id != current_user.id:
            # TODO: Check if user is in same department
            pass

    event_type_enum = None
    if event_type:
        try:
            event_type_enum = AttendanceEventType(event_type)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid event type")

    records = attendance_repo.list_records(
        company_id=current_user.company_id,
        user_id=target_user_id,
        start_date=start_date,
        end_date=end_date,
        event_type=event_type_enum
    )
    return records


# ============ Leave Request Endpoints ============

@router.post("/leaves", response_model=LeaveRequestResponse)
def create_leave_request(
    request: LeaveRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Create new leave request."""
    leave_service = LeaveService(db)

    leave_request = leave_service.create_leave_request(
        company_id=current_user.company_id,
        user_id=current_user.id,
        leave_type=request.leave_type,
        start_date=request.start_date,
        end_date=request.end_date,
        reason=request.reason
    )

    return leave_request


@router.get("/leaves", response_model=List[LeaveRequestResponse])
def list_leave_requests(
    user_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """List leave requests."""
    attendance_repo = AttendanceRepository(db)

    # Filter by role
    target_user_id = user_id
    if current_user.role.value == "employee":
        target_user_id = current_user.id

    status_enum = None
    if status:
        try:
            status_enum = LeaveStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status")

    requests = attendance_repo.list_leave_requests(
        company_id=current_user.company_id,
        user_id=target_user_id,
        status=status_enum,
        start_date=start_date,
        end_date=end_date
    )
    return requests


@router.get("/leaves/{leave_id}", response_model=LeaveRequestDetailResponse)
def get_leave_request(
    leave_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Get leave request details."""
    attendance_repo = AttendanceRepository(db)

    leave_request = attendance_repo.get_leave_request_by_id(leave_id)
    if not leave_request:
        raise HTTPException(status_code=404, detail="Leave request not found")

    # Check permissions
    if current_user.role.value == "employee" and leave_request.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Permission denied")

    # Build response with approvals
    return LeaveRequestDetailResponse(
        **LeaveRequestResponse.model_validate(leave_request).model_dump(),
        approvals=[
            LeaveApprovalResponse.model_validate(a)
            for a in leave_request.approvals
        ]
    )


# ============ Leave Approval Action ============

@router.post("/leaves/{leave_id}/approve")
async def approve_leave_request(
    leave_id: int,
    payload: LeaveApprovalActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Approve or reject a leave request (admin/manager only)."""
    from app.services.approval_service import ApprovalService
    from app.services.line_service import LineService
    from app.repositories.company_repository import CompanyRepository

    if current_user.role.value == "employee":
        raise HTTPException(status_code=403, detail="員工無審批權限")

    attendance_repo = AttendanceRepository(db)
    leave_request = attendance_repo.get_leave_request_by_id(leave_id)
    if not leave_request or leave_request.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="請假申請不存在")

    if leave_request.status != LeaveStatus.PENDING:
        raise HTTPException(status_code=400, detail="此申請已結案")

    # Get LINE channel for notification
    company_repo = CompanyRepository(db)
    channel = company_repo.get_channel_by_company_id(current_user.company_id)
    line_service = LineService(channel.channel_access_token) if channel else None

    approval_service = ApprovalService(db)
    action = payload.action.value if hasattr(payload.action, "value") else payload.action

    if action == "REJECT":
        result_msg = await approval_service._reject(
            line_service, leave_request, current_user, payload.comment
        )
    else:
        result_msg = await approval_service._approve(
            line_service, leave_request, current_user,
            current_user.company_id, payload.comment
        )

    return {"message": result_msg}


# ============ Location PUT / DELETE ============

@router.put("/locations/{location_id}", response_model=AttendanceLocationResponse)
def update_location(
    location_id: int,
    payload: AttendanceLocationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Update attendance location (admin/manager only)."""
    if current_user.role.value not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="需要管理員或主管權限")

    attendance_repo = AttendanceRepository(db)
    location = attendance_repo.get_location_by_id(location_id)
    if not location or location.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="地點不存在")

    if payload.name is not None:
        location.name = payload.name
    if payload.lat is not None:
        location.lat = payload.lat
    if payload.lng is not None:
        location.lng = payload.lng
    if payload.radius_meters is not None:
        location.radius_meters = payload.radius_meters
    if payload.is_active is not None:
        location.is_active = payload.is_active

    return attendance_repo.update_location(location)


@router.delete("/locations/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(
    location_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Delete attendance location (admin only)."""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="需要管理員權限")

    attendance_repo = AttendanceRepository(db)
    location = attendance_repo.get_location_by_id(location_id)
    if not location or location.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="地點不存在")

    attendance_repo.delete_location(location)


# ============ Approval Chains CRUD ============

@router.get("/approval-chains", response_model=List[ApprovalChainResponse])
def list_approval_chains(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """List approval chains for the company (admin only)."""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="需要管理員權限")

    attendance_repo = AttendanceRepository(db)
    return attendance_repo.list_chains_by_company(current_user.company_id)


@router.post("/approval-chains", response_model=ApprovalChainResponse, status_code=status.HTTP_201_CREATED)
def create_approval_chain(
    payload: ApprovalChainCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Create approval chain with steps (admin only)."""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="需要管理員權限")

    attendance_repo = AttendanceRepository(db)

    chain = ApprovalChain(
        company_id=current_user.company_id,
        name=payload.name,
        is_active=True,
    )
    chain = attendance_repo.create_chain(chain)

    for step_data in payload.steps:
        step = ApprovalChainStep(
            chain_id=chain.id,
            step_order=step_data.step_order,
            approver_type=ApproverType(step_data.approver_type),
            approver_user_id=step_data.approver_user_id,
            approver_role=step_data.approver_role,
        )
        attendance_repo.create_chain_step(step)

    # Re-fetch to include steps
    return attendance_repo.get_chain_by_id(chain.id)


@router.put("/approval-chains/{chain_id}", response_model=ApprovalChainResponse)
def update_approval_chain(
    chain_id: int,
    payload: ApprovalChainUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Update approval chain (admin only). Providing steps replaces all existing steps."""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="需要管理員權限")

    attendance_repo = AttendanceRepository(db)
    chain = attendance_repo.get_chain_by_id(chain_id)
    if not chain or chain.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="審批鏈不存在")

    if payload.name is not None:
        chain.name = payload.name
    if payload.is_active is not None:
        chain.is_active = payload.is_active

    if payload.steps is not None:
        # Delete existing steps and recreate
        for step in list(chain.steps):
            db.delete(step)
        db.flush()
        for step_data in payload.steps:
            step = ApprovalChainStep(
                chain_id=chain.id,
                step_order=step_data.step_order,
                approver_type=ApproverType(step_data.approver_type),
                approver_user_id=step_data.approver_user_id,
                approver_role=step_data.approver_role,
            )
            db.add(step)

    return attendance_repo.update_chain(chain)


@router.delete("/approval-chains/{chain_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_approval_chain(
    chain_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Delete approval chain (admin only)."""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="需要管理員權限")

    attendance_repo = AttendanceRepository(db)
    chain = attendance_repo.get_chain_by_id(chain_id)
    if not chain or chain.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="審批鏈不存在")

    attendance_repo.delete_chain(chain)