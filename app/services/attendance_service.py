"""Attendance service."""
from datetime import date, datetime
from typing import List, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.attendance import (
    AttendanceLocation, AttendanceRecord, AttendanceEventType,
    AttendanceSource, LeaveRequest, LeaveStatus, LeaveApproval, ApprovalAction
)
from app.models.user import User
from app.repositories.attendance_repository import AttendanceRepository
from app.repositories.user_repository import UserRepository
from app.utils.geofence import check_location_validity

settings = get_settings()


class AttendanceService:
    """Attendance business logic."""

    def __init__(self, db: Session):
        self.db = db
        self.attendance_repo = AttendanceRepository(db)
        self.user_repo = UserRepository(db)

    async def verify_liff_token(self, liff_token: str) -> Optional[str]:
        """Verify LIFF token and return LINE User ID."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.line.me/v2/profile",
                    headers={"Authorization": f"Bearer {liff_token}"},
                    timeout=10.0
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("userId")
                return None
        except Exception as e:
            print(f"Error verifying LIFF token: {e}")
            return None

    def get_allowed_locations(self, company_id: int, user_id: int) -> List[AttendanceLocation]:
        """Get all allowed locations for user (company-wide + user-specific)."""
        return self.attendance_repo.list_locations_by_company(company_id, user_id)

    def create_check_in(
        self,
        company_id: int,
        user_id: int,
        event_type: AttendanceEventType,
        lat: float,
        lng: float,
        source: AttendanceSource = AttendanceSource.LIFF,
        note: Optional[str] = None
    ) -> Tuple[AttendanceRecord, bool]:
        """Create attendance check-in record.

        Returns:
            Tuple of (record, is_valid_location)
        """
        # Get allowed locations
        locations = self.get_allowed_locations(company_id, user_id)

        # Check location validity
        is_valid, matched_location = check_location_validity(lat, lng, locations)

        # Create record
        record = AttendanceRecord(
            company_id=company_id,
            user_id=user_id,
            event_type=event_type,
            source=source,
            lat=lat,
            lng=lng,
            is_valid_location=is_valid if locations else None,
            location_id=matched_location.id if matched_location else None,
            note=note
        )

        return self.attendance_repo.create_record(record), is_valid

    def get_last_event_type(self, user_id: int) -> Optional[AttendanceEventType]:
        """Get user's last attendance event type for today."""
        last_record = self.attendance_repo.get_last_record_today(user_id)
        return last_record.event_type if last_record else None

    def get_next_event_types(self, user_id: int) -> List[AttendanceEventType]:
        """Get valid next event types based on user's last event."""
        last_event = self.get_last_event_type(user_id)

        if last_event is None:
            return [AttendanceEventType.CHECK_IN]
        elif last_event == AttendanceEventType.CHECK_IN:
            return [AttendanceEventType.WORK_LEAVE, AttendanceEventType.CHECK_OUT]
        elif last_event == AttendanceEventType.WORK_LEAVE:
            return [AttendanceEventType.WORK_RETURN]
        elif last_event == AttendanceEventType.WORK_RETURN:
            return [AttendanceEventType.WORK_LEAVE, AttendanceEventType.CHECK_OUT]
        elif last_event == AttendanceEventType.CHECK_OUT:
            return []  # Already checked out

        return [AttendanceEventType.CHECK_IN]


class LeaveService:
    """Leave request business logic."""

    def __init__(self, db: Session):
        self.db = db
        self.attendance_repo = AttendanceRepository(db)
        self.user_repo = UserRepository(db)

    def create_leave_request(
        self,
        company_id: int,
        user_id: int,
        leave_type: str,
        start_date: date,
        end_date: date,
        reason: Optional[str] = None
    ) -> LeaveRequest:
        """Create new leave request."""
        request = LeaveRequest(
            company_id=company_id,
            user_id=user_id,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=reason,
            status=LeaveStatus.PENDING,
            current_step=0
        )
        return self.attendance_repo.create_leave_request(request)

    def process_approval(
        self,
        leave_request: LeaveRequest,
        approver: User,
        action: ApprovalAction,
        comment: Optional[str] = None
    ) -> LeaveRequest:
        """Process a leave approval/rejection."""
        # Create approval record
        approval = LeaveApproval(
            leave_request_id=leave_request.id,
            step_order=leave_request.current_step,
            approver_id=approver.id,
            action=action,
            comment=comment
        )
        self.attendance_repo.create_leave_approval(approval)

        if action == ApprovalAction.REJECT:
            # Reject the request
            leave_request.status = LeaveStatus.REJECTED
        else:
            # Approve - check if there are more steps
            chain = leave_request.chain
            if chain and leave_request.current_step < len(chain.steps):
                leave_request.current_step += 1
                if leave_request.current_step >= len(chain.steps):
                    leave_request.status = LeaveStatus.APPROVED
            else:
                # No more steps or no chain
                leave_request.status = LeaveStatus.APPROVED

        return self.attendance_repo.update_leave_request(leave_request)