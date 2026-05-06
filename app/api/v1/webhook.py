"""LINE Webhook endpoint."""
import hashlib
import hmac
import json
import base64
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.core.redis import mark_message_processed, is_message_processed
from app.repositories.company_repository import CompanyRepository
from app.repositories.user_repository import UserRepository
from app.repositories.attendance_repository import AttendanceRepository
from app.services.line_service import LineService
from app.services.attendance_service import LeaveService
from app.services.approval_service import ApprovalService
from app.ai.graph.builder import get_orchestrator_graph
from app.ai.graph.nodes.leave_flow_node import clear_leave_flow, get_leave_flow_data

router = APIRouter()


class LineEvent(BaseModel):
    """LINE event model."""
    type: str
    timestamp: int
    source: Dict[str, Any]
    message: Optional[Dict[str, Any]] = None
    postback: Optional[Dict[str, Any]] = None


class WebhookPayload(BaseModel):
    """LINE Webhook payload."""
    destination: str
    events: List[LineEvent]


def verify_line_signature(
    body: bytes,
    signature: str,
    channel_secret: str
) -> bool:
    """Verify LINE webhook signature."""
    if not signature or not channel_secret:
        return False

    # Create HMAC-SHA256
    hash = hmac.new(
        channel_secret.encode('utf-8'),
        body,
        hashlib.sha256
    ).digest()

    # Base64 encode
    expected_signature = base64.b64encode(hash).decode('utf-8')

    return hmac.compare_digest(signature, expected_signature)


async def process_webhook_event(
    event: LineEvent,
    company_id: int,
    channel: Any,
    db: Session
) -> None:
    """Process a single LINE event asynchronously."""
    # Get message ID for idempotency
    message_id = None
    if event.message and "id" in event.message:
        message_id = str(event.message["id"])
    elif event.type == "postback":
        # Use timestamp + source as pseudo-id for postbacks
        message_id = f"postback:{event.timestamp}:{event.source.get('userId', 'unknown')}"
    else:
        # Skip events without identifiable ID
        return

    # Check idempotency
    if is_message_processed(message_id):
        print(f"Message {message_id} already processed, skipping")
        return

    # Mark as processed
    mark_message_processed(message_id)

    # Initialize LINE service
    line_service = LineService(channel.channel_access_token)

    # Get user info
    line_user_id = event.source.get("userId")
    print(f"[webhook] line_user_id={line_user_id} company_id={company_id}")
    if not line_user_id:
        return

    # Task 13.3: Handle approval postback events before passing to LangGraph
    if event.type == "postback" and event.postback:
        postback_data = event.postback.get("data", "")
        params = dict(p.split("=", 1) for p in postback_data.split("&") if "=" in p)
        action = params.get("action")
        if action in ("approve", "reject"):
            leave_id = params.get("leave_id")
            if leave_id and leave_id.isdigit():
                approval_service = ApprovalService(db)
                response_msg = await approval_service.handle_approval_postback(
                    line_service=line_service,
                    company_id=company_id,
                    approver_line_user_id=line_user_id,
                    leave_request_id=int(leave_id),
                    action=action,
                )
                await line_service.send_text_message(line_user_id, response_msg)
                return

    # Get orchestrator graph
    graph = get_orchestrator_graph()

    # Prepare state for LangGraph
    state = {
        "company_id": company_id,
        "line_user_id": line_user_id,
        "event_type": event.type,
        "message": event.message.get("text", "") if event.message else "",
        "message_type": event.message.get("type") if event.message else None,
        "postback": event.postback,
        "timestamp": event.timestamp,
    }

    try:
        # Execute graph with recursion limit
        result = graph.invoke(state, config={"recursion_limit": 10})

        # Send response if any
        response_text = result.get("response")
        if response_text:
            await line_service.send_text_message(line_user_id, response_text)

        # Handle leave flow completion
        context = result.get("context", {})
        if context.get("leave_flow_completed") and context.get("leave_request_data"):
            await handle_leave_request_submission(
                db, line_service, company_id, line_user_id, context["leave_request_data"]
            )

    except Exception as e:
        print(f"Error processing event: {e}")
        # Send fallback message
        await line_service.send_text_message(
            line_user_id,
            "抱歉，目前無法處理您的請求，請稍後再試。"
        )


async def handle_leave_request_submission(
    db: Session,
    line_service: LineService,
    company_id: int,
    line_user_id: str,
    leave_data: Dict[str, Any]
) -> None:
    """Create leave request and send notifications."""
    try:
        # Find user
        user_repo = UserRepository(db)
        user = user_repo.get_by_line_user_id(company_id, line_user_id)

        if not user:
            await line_service.send_text_message(
                line_user_id,
                "無法找到您的員工資料，請聯絡管理者。"
            )
            return

        # Create leave request
        leave_service = LeaveService(db)
        from datetime import datetime

        leave_request = leave_service.create_leave_request(
            company_id=company_id,
            user_id=user.id,
            leave_type=leave_data["leave_type"],
            start_date=datetime.strptime(leave_data["start_date"], "%Y-%m-%d").date(),
            end_date=datetime.strptime(leave_data["end_date"], "%Y-%m-%d").date(),
            reason=leave_data.get("reason", "")
        )

        # Clear leave flow state
        clear_leave_flow(company_id, line_user_id)

        # Send confirmation to user
        await line_service.send_text_message(
            line_user_id,
            f"✅ 請假申請已提交！\n\n"
            f"假別: {leave_data['leave_type']}\n"
            f"日期: {leave_data['start_date']} ~ {leave_data['end_date']}\n"
            f"狀態: 等待審批\n\n"
            f"申請編號: #{leave_request.id}"
        )

        # Send approval notification to first approver
        approval_service = ApprovalService(db)
        await approval_service.initiate_approval(
            line_service, leave_request, user, company_id
        )

    except Exception as e:
        print(f"Error creating leave request: {e}")
        await line_service.send_text_message(
            line_user_id,
            "請假申請提交失敗，請稍後再試或聯絡管理者。"
        )


@router.post("/webhook")
async def line_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_line_signature: Optional[str] = Header(None, alias="X-Line-Signature"),
    db: Session = Depends(get_db_session),
):
    """Receive LINE webhook events."""
    # Read raw body
    body = await request.body()

    # Parse payload to get destination
    try:
        payload = json.loads(body)
        destination = payload.get("destination")
        events_data = payload.get("events", [])
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    if not destination:
        raise HTTPException(status_code=400, detail="Missing destination")

    # Find company by LINE Bot User ID
    company_repo = CompanyRepository(db)
    channel = company_repo.get_channel_by_bot_user_id(destination)

    if not channel:
        raise HTTPException(status_code=400, detail="Unknown destination")

    # Verify signature
    if not verify_line_signature(body, x_line_signature or "", channel.channel_secret):
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Parse events
    events = [LineEvent(**e) for e in events_data]

    # Process events asynchronously
    for event in events:
        background_tasks.add_task(
            process_webhook_event,
            event,
            channel.company_id,
            channel,
            db
        )

    # Return 200 immediately per LINE requirements
    return {"status": "ok"}
