"""Attendance repository."""
from datetime import date, datetime
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from app.models.attendance import (
    AttendanceLocation, AttendanceRecord, AttendanceEventType,
    ApprovalChain, ApprovalChainStep, LeaveRequest, LeaveApproval
)
from app.models.user import User, UserRole


class AttendanceRepository:
    """Attendance data access."""

    def __init__(self, db: Session):
        self.db = db

    # ============ Locations ============

    def get_location_by_id(self, location_id: int) -> Optional[AttendanceLocation]:
        """Get location by ID."""
        return self.db.query(AttendanceLocation).filter(
            AttendanceLocation.id == location_id
        ).first()

    def list_locations_by_company(
        self,
        company_id: int,
        user_id: Optional[int] = None
    ) -> List[AttendanceLocation]:
        """List locations for company (company-wide or user-specific)."""
        query = self.db.query(AttendanceLocation).filter(
            AttendanceLocation.company_id == company_id,
            AttendanceLocation.is_active == True
        )

        if user_id:
            # Get company-wide locations OR user-specific locations
            query = query.filter(
                (AttendanceLocation.user_id.is_(None)) |
                (AttendanceLocation.user_id == user_id)
            )
        else:
            # Only company-wide locations
            query = query.filter(AttendanceLocation.user_id.is_(None))

        return query.all()

    def create_location(self, location: AttendanceLocation) -> AttendanceLocation:
        """Create new location."""
        self.db.add(location)
        self.db.commit()
        self.db.refresh(location)
        return location

    def update_location(self, location: AttendanceLocation) -> AttendanceLocation:
        """Update location."""
        self.db.commit()
        self.db.refresh(location)
        return location

    def delete_location(self, location: AttendanceLocation) -> None:
        """Delete location."""
        self.db.delete(location)
        self.db.commit()

    # ============ Records ============

    def get_record_by_id(self, record_id: int) -> Optional[AttendanceRecord]:
        """Get record by ID."""
        return self.db.query(AttendanceRecord).filter(
            AttendanceRecord.id == record_id
        ).first()

    def get_last_record_today(self, user_id: int) -> Optional[AttendanceRecord]:
        """Get user's last record for today."""
        today = date.today()
        return self.db.query(AttendanceRecord).filter(
            AttendanceRecord.user_id == user_id,
            AttendanceRecord.recorded_at >= today
        ).order_by(desc(AttendanceRecord.recorded_at)).first()

    def list_records(
        self,
        company_id: int,
        user_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        event_type: Optional[AttendanceEventType] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[AttendanceRecord]:
        """List attendance records with filters."""
        query = self.db.query(AttendanceRecord).filter(
            AttendanceRecord.company_id == company_id
        )

        if user_id:
            query = query.filter(AttendanceRecord.user_id == user_id)

        if start_date:
            query = query.filter(AttendanceRecord.recorded_at >= start_date)

        if end_date:
            query = query.filter(AttendanceRecord.recorded_at <= end_date)

        if event_type:
            query = query.filter(AttendanceRecord.event_type == event_type)

        return query.order_by(desc(AttendanceRecord.recorded_at)).offset(skip).limit(limit).all()

    def create_record(self, record: AttendanceRecord) -> AttendanceRecord:
        """Create new attendance record."""
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    # ============ Approval Chains ============

    def get_chain_by_id(self, chain_id: int) -> Optional[ApprovalChain]:
        """Get approval chain by ID."""
        return self.db.query(ApprovalChain).filter(
            ApprovalChain.id == chain_id
        ).first()

    def list_chains_by_company(self, company_id: int, active_only: bool = False) -> List[ApprovalChain]:
        """List approval chains for company."""
        query = self.db.query(ApprovalChain).filter(
            ApprovalChain.company_id == company_id
        )
        if active_only:
            query = query.filter(ApprovalChain.is_active == True)
        return query.all()

    def create_chain(self, chain: ApprovalChain) -> ApprovalChain:
        """Create new approval chain."""
        self.db.add(chain)
        self.db.commit()
        self.db.refresh(chain)
        return chain

    def create_chain_step(self, step: ApprovalChainStep) -> ApprovalChainStep:
        """Create new chain step."""
        self.db.add(step)
        self.db.commit()
        self.db.refresh(step)
        return step

    def update_chain(self, chain: ApprovalChain) -> ApprovalChain:
        """Update approval chain."""
        self.db.commit()
        self.db.refresh(chain)
        return chain

    def delete_chain(self, chain: ApprovalChain) -> None:
        """Delete approval chain (cascades to steps)."""
        self.db.delete(chain)
        self.db.commit()

    # ============ Leave Requests ============

    def get_leave_request_by_id(self, request_id: int) -> Optional[LeaveRequest]:
        """Get leave request by ID."""
        return self.db.query(LeaveRequest).filter(
            LeaveRequest.id == request_id
        ).first()

    def list_leave_requests(
        self,
        company_id: int,
        user_id: Optional[int] = None,
        status: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[LeaveRequest]:
        """List leave requests with filters."""
        query = self.db.query(LeaveRequest).filter(
            LeaveRequest.company_id == company_id
        )

        if user_id:
            query = query.filter(LeaveRequest.user_id == user_id)

        if status:
            query = query.filter(LeaveRequest.status == status)

        if start_date:
            query = query.filter(LeaveRequest.start_date >= start_date)

        if end_date:
            query = query.filter(LeaveRequest.end_date <= end_date)

        return query.order_by(desc(LeaveRequest.created_at)).offset(skip).limit(limit).all()

    def create_leave_request(self, request: LeaveRequest) -> LeaveRequest:
        """Create new leave request."""
        self.db.add(request)
        self.db.commit()
        self.db.refresh(request)
        return request

    def update_leave_request(self, request: LeaveRequest) -> LeaveRequest:
        """Update leave request."""
        self.db.commit()
        self.db.refresh(request)
        return request

    def create_leave_approval(self, approval: LeaveApproval) -> LeaveApproval:
        """Create leave approval record."""
        self.db.add(approval)
        self.db.commit()
        self.db.refresh(approval)
        return approval