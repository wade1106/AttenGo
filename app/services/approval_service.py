"""Approval flow service for leave requests."""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.attendance import (
    ApprovalChain, ApprovalChainStep, ApproverType,
    LeaveRequest, LeaveApproval, LeaveStatus, ApprovalAction,
)
from app.models.user import User, UserRole
from app.repositories.attendance_repository import AttendanceRepository
from app.repositories.user_repository import UserRepository
from app.services.line_service import LineService

LEAVE_TYPE_LABELS = {
    "ANNUAL": "年假",
    "SICK": "病假",
    "PERSONAL": "事假",
    "OTHER": "其他假",
}


class ApprovalService:
    """Handles leave request approval workflow."""

    def __init__(self, db: Session):
        self.db = db
        self.attendance_repo = AttendanceRepository(db)
        self.user_repo = UserRepository(db)

    # ------------------------------------------------------------------ #
    # Task 13.1 - Approver lookup                                         #
    # ------------------------------------------------------------------ #

    def find_approver_for_step(
        self, step: ApprovalChainStep, company_id: int
    ) -> Optional[User]:
        """Return the User who should approve a given chain step.

        Supports two approver types:
        - SPECIFIC_USER: directly named user
        - ROLE: first active user with the given role in the company
        """
        if step.approver_type == ApproverType.SPECIFIC_USER:
            if step.approver_user_id:
                return self.user_repo.get_by_id(step.approver_user_id)
            return None

        if step.approver_type == ApproverType.ROLE and step.approver_role:
            try:
                role = UserRole(step.approver_role)
            except ValueError:
                return None
            users = self.db.query(User).filter(
                User.company_id == company_id,
                User.role == role,
                User.is_active == True,
            ).all()
            return users[0] if users else None

        return None

    # ------------------------------------------------------------------ #
    # Task 13.4 - Default single-level manager fallback                  #
    # ------------------------------------------------------------------ #

    def find_default_approver(self, company_id: int) -> Optional[User]:
        """Return the first active manager (or admin) when no chain is set."""
        manager = self.db.query(User).filter(
            User.company_id == company_id,
            User.role == UserRole.MANAGER,
            User.is_active == True,
        ).first()
        if manager:
            return manager
        # Fall back to first admin if no manager exists
        return self.db.query(User).filter(
            User.company_id == company_id,
            User.role == UserRole.ADMIN,
            User.is_active == True,
        ).first()

    def get_current_approver(
        self, leave_request: LeaveRequest, company_id: int
    ) -> Optional[User]:
        """Get the approver for the leave request's current step.

        Uses approval chain if set; otherwise uses single-level manager fallback.
        """
        chain = leave_request.chain
        if chain and chain.steps:
            step_index = leave_request.current_step
            if step_index < len(chain.steps):
                step = chain.steps[step_index]
                return self.find_approver_for_step(step, company_id)
        # Task 13.4: no chain → default manager
        return self.find_default_approver(company_id)

    # ------------------------------------------------------------------ #
    # Task 13.2 - Send LINE approval notification                        #
    # ------------------------------------------------------------------ #

    async def send_approval_notification(
        self,
        line_service: LineService,
        approver: User,
        leave_request: LeaveRequest,
        requester: User,
    ) -> bool:
        """Send Flex Message to approver with approve/reject postback buttons."""
        if not approver.line_user_id:
            print(
                f"Approver {approver.id} has no LINE ID; cannot send notification."
            )
            return False

        leave_type_label = LEAVE_TYPE_LABELS.get(
            leave_request.leave_type.value
            if hasattr(leave_request.leave_type, "value")
            else str(leave_request.leave_type),
            str(leave_request.leave_type),
        )

        summary = (
            f"申請人：{requester.name}\n"
            f"假別：{leave_type_label}\n"
            f"日期：{leave_request.start_date} ～ {leave_request.end_date}\n"
            f"原因：{leave_request.reason or '（未填寫）'}"
        )

        flex_body = {
            "type": "bubble",
            "header": {
                "type": "box",
                "layout": "vertical",
                "contents": [
                    {
                        "type": "text",
                        "text": "📋 請假審批通知",
                        "weight": "bold",
                        "size": "lg",
                        "color": "#1DB446",
                    }
                ],
            },
            "body": {
                "type": "box",
                "layout": "vertical",
                "spacing": "md",
                "contents": [
                    {
                        "type": "text",
                        "text": summary,
                        "wrap": True,
                        "size": "sm",
                        "color": "#555555",
                    }
                ],
            },
            "footer": {
                "type": "box",
                "layout": "horizontal",
                "spacing": "sm",
                "contents": [
                    {
                        "type": "button",
                        "style": "primary",
                        "color": "#1DB446",
                        "action": {
                            "type": "postback",
                            "label": "核准",
                            "data": f"action=approve&leave_id={leave_request.id}",
                        },
                    },
                    {
                        "type": "button",
                        "style": "secondary",
                        "action": {
                            "type": "postback",
                            "label": "駁回",
                            "data": f"action=reject&leave_id={leave_request.id}",
                        },
                    },
                ],
            },
        }

        return await line_service.send_flex_message(
            approver.line_user_id,
            f"【請假審批】{requester.name} 申請 {leave_type_label}",
            flex_body,
        )

    # ------------------------------------------------------------------ #
    # Task 13.3 - Postback handler                                       #
    # ------------------------------------------------------------------ #

    async def handle_approval_postback(
        self,
        line_service: LineService,
        company_id: int,
        approver_line_user_id: str,
        leave_request_id: int,
        action: str,
        comment: Optional[str] = None,
    ) -> str:
        """Process approve/reject postback from approver.

        Returns a response message to send back to the approver.
        """
        leave_request = self.attendance_repo.get_leave_request_by_id(leave_request_id)
        if not leave_request or leave_request.company_id != company_id:
            return "找不到該請假申請。"

        if leave_request.status != LeaveStatus.PENDING:
            return "此申請已結案，無需再操作。"

        # Verify the approver
        approver = self.user_repo.get_by_line_user_id(company_id, approver_line_user_id)
        if not approver:
            return "無法確認您的身份，請聯絡管理者。"

        if action == "reject":
            return await self._reject(line_service, leave_request, approver, comment)
        elif action == "approve":
            return await self._approve(line_service, leave_request, approver, company_id, comment)
        else:
            return "不認識的操作，請重試。"

    async def _reject(
        self,
        line_service: LineService,
        leave_request: LeaveRequest,
        approver: User,
        comment: Optional[str],
    ) -> str:
        """Reject the leave request and notify requester."""
        approval = LeaveApproval(
            leave_request_id=leave_request.id,
            step_order=leave_request.current_step,
            approver_id=approver.id,
            action=ApprovalAction.REJECT,
            comment=comment,
        )
        self.attendance_repo.create_leave_approval(approval)

        leave_request.status = LeaveStatus.REJECTED
        self.attendance_repo.update_leave_request(leave_request)

        # Notify requester
        requester = self.user_repo.get_by_id(leave_request.user_id)
        if requester and requester.line_user_id:
            leave_type_label = LEAVE_TYPE_LABELS.get(
                leave_request.leave_type.value
                if hasattr(leave_request.leave_type, "value")
                else str(leave_request.leave_type),
                str(leave_request.leave_type),
            )
            msg = (
                f"❌ 您的請假申請已被駁回。\n\n"
                f"假別：{leave_type_label}\n"
                f"日期：{leave_request.start_date} ～ {leave_request.end_date}\n"
                f"審批者：{approver.name}"
            )
            if comment:
                msg += f"\n備註：{comment}"
            await line_service.send_text_message(requester.line_user_id, msg)

        return f"已駁回申請 #{leave_request.id}。"

    async def _approve(
        self,
        line_service: LineService,
        leave_request: LeaveRequest,
        approver: User,
        company_id: int,
        comment: Optional[str],
    ) -> str:
        """Approve the current step; advance chain or finalize."""
        approval = LeaveApproval(
            leave_request_id=leave_request.id,
            step_order=leave_request.current_step,
            approver_id=approver.id,
            action=ApprovalAction.APPROVE,
            comment=comment,
        )
        self.attendance_repo.create_leave_approval(approval)

        chain = leave_request.chain
        total_steps = len(chain.steps) if chain else 1

        leave_request.current_step += 1

        if leave_request.current_step >= total_steps:
            # Final approval
            leave_request.status = LeaveStatus.APPROVED
            self.attendance_repo.update_leave_request(leave_request)
            await self._notify_requester_approved(line_service, leave_request)
            return f"已核准申請 #{leave_request.id}，請假已正式核准！"
        else:
            # Advance to next step — notify next approver
            self.attendance_repo.update_leave_request(leave_request)
            next_approver = self.get_current_approver(leave_request, company_id)
            if next_approver:
                requester = self.user_repo.get_by_id(leave_request.user_id)
                if requester:
                    await self.send_approval_notification(
                        line_service, next_approver, leave_request, requester
                    )
            return f"已核准此步驟（第 {leave_request.current_step}/{total_steps} 關），已通知下一位審批者。"

    async def _notify_requester_approved(
        self,
        line_service: LineService,
        leave_request: LeaveRequest,
    ) -> None:
        """Notify requester that the leave request is finally approved."""
        requester = self.user_repo.get_by_id(leave_request.user_id)
        if requester and requester.line_user_id:
            leave_type_label = LEAVE_TYPE_LABELS.get(
                leave_request.leave_type.value
                if hasattr(leave_request.leave_type, "value")
                else str(leave_request.leave_type),
                str(leave_request.leave_type),
            )
            msg = (
                f"✅ 您的請假申請已核准！\n\n"
                f"假別：{leave_type_label}\n"
                f"日期：{leave_request.start_date} ～ {leave_request.end_date}"
            )
            await line_service.send_text_message(requester.line_user_id, msg)

    # ------------------------------------------------------------------ #
    # Convenience: initiate first approval notification after submission  #
    # ------------------------------------------------------------------ #

    async def initiate_approval(
        self,
        line_service: LineService,
        leave_request: LeaveRequest,
        requester: User,
        company_id: int,
    ) -> None:
        """Send approval notification to the first approver after leave submission."""
        approver = self.get_current_approver(leave_request, company_id)
        if not approver:
            print(f"No approver found for company {company_id}; skipping notification.")
            return
        await self.send_approval_notification(line_service, approver, leave_request, requester)