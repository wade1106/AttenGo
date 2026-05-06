"""Leave request conversation flow node for LangGraph.

This module implements a state machine for collecting leave request information
through LINE conversation.

States:
    IDLE: Initial state, waiting for leave intent
    COLLECT_DATES: Collecting start and end dates
    COLLECT_TYPE: Collecting leave type
    COLLECT_REASON: Collecting reason (optional)
    CONFIRMING: Confirming all information
    SUBMITTED: Request submitted
"""
from datetime import datetime, date
from enum import Enum as PyEnum
from typing import Dict, Any, Optional, Literal

from pydantic import BaseModel, Field

from app.ai.graph.state import AgentState
from app.ai.memory.short_memory import LeaveFlowMemory
from app.core.ai_config import get_llm
from app.models.attendance import LeaveType


class LeaveFlowState(str, PyEnum):
    """Leave conversation flow states."""
    IDLE = "IDLE"
    COLLECT_DATES = "COLLECT_DATES"
    COLLECT_TYPE = "COLLECT_TYPE"
    COLLECT_REASON = "COLLECT_REASON"
    CONFIRMING = "CONFIRMING"
    SUBMITTED = "SUBMITTED"


class LeaveRequestData(BaseModel):
    """Structured leave request data."""
    start_date: Optional[str] = Field(None, description="Start date in YYYY-MM-DD format")
    end_date: Optional[str] = Field(None, description="End date in YYYY-MM-DD format")
    leave_type: Optional[str] = Field(None, description="Leave type: ANNUAL, SICK, PERSONAL, OTHER")
    reason: Optional[str] = Field(None, description="Reason for leave (optional)")


class DateExtraction(BaseModel):
    """Date extraction output from LLM."""
    start_date: Optional[str] = Field(None, description="Start date in YYYY-MM-DD format or None if not specified")
    end_date: Optional[str] = Field(None, description="End date in YYYY-MM-DD format or None if not specified")
    is_range: bool = Field(False, description="Whether a date range was specified")


class LeaveTypeExtraction(BaseModel):
    """Leave type extraction output from LLM."""
    leave_type: Optional[str] = Field(None, description="One of: ANNUAL, SICK, PERSONAL, OTHER")
    confidence: float = Field(0.0, description="Confidence score 0.0-1.0")


# Quick reply options for leave types
LEAVE_TYPE_OPTIONS = {
    "ANNUAL": {"label": "年假", "keyword": ["年假", "特休", "有薪假"]},
    "SICK": {"label": "病假", "keyword": ["病假", "生病", "不舒服"]},
    "PERSONAL": {"label": "事假", "keyword": ["事假", "私事"]},
    "OTHER": {"label": "其他", "keyword": ["其他", "喪假", "婚假", "產假"]},
}


def parse_date_input(text: str) -> tuple[Optional[str], Optional[str]]:
    """Parse date input from user message.

    Handles various formats:
    - "明天" -> tomorrow
    - "下周一" -> next Monday
    - "12/25" -> current year
    - "2024-12-25" -> exact date
    - "12/25-12/27" -> date range
    """
    text = text.strip()

    # Try to use LLM for date extraction
    try:
        structured_llm = get_llm().with_structured_output(DateExtraction).with_retry(stop_after_attempt=2)

        today = date.today().strftime("%Y-%m-%d")

        prompt = f"""Parse the following date input and extract start and end dates.
Today's date is {today}.

User input: "{text}"

Handle these patterns:
- "明天" -> tomorrow
- "下周一" -> next Monday
- "12/25" or "12/25-12/27" -> specific dates (assume current year)
- "2024-12-25" -> exact date

Return dates in YYYY-MM-DD format."""

        result = structured_llm.invoke(prompt)
        return result.start_date, result.end_date
    except Exception as e:
        print(f"[parse_date_input] LLM error: {e}")
        return None, None


def detect_leave_type(text: str) -> tuple[Optional[str], float]:
    """Detect leave type from user message.

    Returns:
        Tuple of (leave_type, confidence)
    """
    text = text.lower()

    # Keyword matching first
    for leave_type, info in LEAVE_TYPE_OPTIONS.items():
        for keyword in info["keyword"]:
            if keyword in text:
                return leave_type, 0.9

    # Fall back to LLM
    try:
        structured_llm = get_llm().with_structured_output(LeaveTypeExtraction).with_retry(stop_after_attempt=2)

        prompt = f"""Determine the leave type from this user input.

User input: "{text}"

Options:
- ANNUAL: 年假, 特休, 有薪假
- SICK: 病假, 生病, 不舒服
- PERSONAL: 事假, 私事
- OTHER: 其他類型

Return the leave type and confidence."""

        result = structured_llm.invoke(prompt)
        if result.confidence > 0.6:
            return result.leave_type, result.confidence
    except Exception:
        pass

    return None, 0.0


def get_or_create_flow_state(company_id: int, line_user_id: str) -> Dict[str, Any]:
    """Get existing flow state or create new one."""
    state = LeaveFlowMemory.get(company_id, line_user_id)
    if state is None:
        state = {
            "state": LeaveFlowState.IDLE.value,
            "data": {},
            "created_at": datetime.now().isoformat(),
        }
    return state


def save_flow_state(company_id: int, line_user_id: str, state: Dict[str, Any]) -> None:
    """Save flow state to Redis with 30 minute TTL."""
    LeaveFlowMemory.set(company_id, line_user_id, state, ttl=1800)


def format_leave_summary(data: Dict[str, Any]) -> str:
    """Format leave request data for confirmation message."""
    leave_type_labels = {
        "ANNUAL": "年假",
        "SICK": "病假",
        "PERSONAL": "事假",
        "OTHER": "其他",
    }

    lines = [
        "📋 請假申請確認",
        "",
        f"📅 日期: {data.get('start_date')} ~ {data.get('end_date')}",
        f"📌 假別: {leave_type_labels.get(data.get('leave_type'), data.get('leave_type', '未知'))}",
    ]

    if data.get('reason'):
        lines.append(f"📝 原因: {data['reason']}")
    else:
        lines.append("📝 原因: (無)")

    lines.extend([
        "",
        "請確認以上資訊是否正確？",
        "輸入「確認」提交申請，或「修改」重新填寫",
    ])

    return "\n".join(lines)


def leave_flow_node(state: AgentState) -> Dict[str, Any]:
    """Main leave flow conversation handler.

    This node manages the state machine for collecting leave request information.
    """
    company_id = state["company_id"]
    line_user_id = state["line_user_id"]
    message = state.get("message", "").strip()

    # Get current flow state
    flow_state = get_or_create_flow_state(company_id, line_user_id)
    current_state = LeaveFlowState(flow_state.get("state", "IDLE"))
    data = flow_state.get("data", {})

    response = None

    # Handle user intent to cancel
    if message in ["取消", "不請了", "算了"]:
        LeaveFlowMemory.delete(company_id, line_user_id)
        return {
            "response": "已取消請假申請。",
            "context": {**state.get("context", {}), "leave_flow_completed": True}
        }

    # State machine
    if current_state == LeaveFlowState.IDLE:
        # Start collecting dates
        flow_state["state"] = LeaveFlowState.COLLECT_DATES.value
        save_flow_state(company_id, line_user_id, flow_state)
        response = "請輸入請假日期\n格式: 2024-12-25 或 12/25-12/27"

    elif current_state == LeaveFlowState.COLLECT_DATES:
        start_date, end_date = parse_date_input(message)

        if start_date:
            data["start_date"] = start_date
            data["end_date"] = end_date or start_date
            flow_state["data"] = data
            flow_state["state"] = LeaveFlowState.COLLECT_TYPE.value
            save_flow_state(company_id, line_user_id, flow_state)

            # Show leave type quick reply options
            options_text = " | ".join([f"{info['label']}" for _, info in LEAVE_TYPE_OPTIONS.items()])
            response = f"請選擇假別:\n{options_text}\n\n(直接輸入假別名稱)"
        else:
            response = "無法解析日期，請使用格式: 2024-12-25 或 12/25"

    elif current_state == LeaveFlowState.COLLECT_TYPE:
        leave_type, confidence = detect_leave_type(message)

        if leave_type and confidence > 0.5:
            data["leave_type"] = leave_type
            flow_state["data"] = data
            flow_state["state"] = LeaveFlowState.COLLECT_REASON.value
            save_flow_state(company_id, line_user_id, flow_state)

            response = "請輸入請假原因（可選），或直接輸入「跳過」"
        else:
            options_text = " | ".join([f"{info['label']}" for _, info in LEAVE_TYPE_OPTIONS.items()])
            response = f"請選擇有效的假別:\n{options_text}"

    elif current_state == LeaveFlowState.COLLECT_REASON:
        if message not in ["跳過", "無", "沒有"]:
            data["reason"] = message
        else:
            data["reason"] = ""

        flow_state["data"] = data
        flow_state["state"] = LeaveFlowState.CONFIRMING.value
        save_flow_state(company_id, line_user_id, flow_state)

        response = format_leave_summary(data)

    elif current_state == LeaveFlowState.CONFIRMING:
        if message in ["確認", "是", "yes", "確定"]:
            # Mark as submitted - the actual database creation will be handled
            # by the calling service
            flow_state["state"] = LeaveFlowState.SUBMITTED.value
            save_flow_state(company_id, line_user_id, flow_state)

            response = "請假申請已提交，正在處理..."

            return {
                "response": response,
                "context": {
                    **state.get("context", {}),
                    "leave_flow_completed": True,
                    "leave_request_data": data
                }
            }
        elif message in ["修改", "重填", "no"]:
            # Reset to IDLE
            LeaveFlowMemory.delete(company_id, line_user_id)
            flow_state = {
                "state": LeaveFlowState.IDLE.value,
                "data": {},
                "created_at": datetime.now().isoformat(),
            }
            save_flow_state(company_id, line_user_id, flow_state)
            response = "重新填寫請假申請。請輸入請假日期:"
        else:
            response = format_leave_summary(data) + "\n\n請輸入「確認」或「修改」"

    else:
        response = "請假流程已完成。"
        LeaveFlowMemory.delete(company_id, line_user_id)

    return {
        "response": response,
        "context": {**state.get("context", {}), "leave_flow_state": flow_state["state"]}
    }


def is_in_leave_flow(company_id: int, line_user_id: str) -> bool:
    """Check if user is currently in leave flow."""
    state = LeaveFlowMemory.get(company_id, line_user_id)
    if state is None:
        return False
    current_state = state.get("state", LeaveFlowState.IDLE.value)
    return current_state not in [LeaveFlowState.IDLE.value, LeaveFlowState.SUBMITTED.value]


def get_leave_flow_data(company_id: int, line_user_id: str) -> Optional[Dict[str, Any]]:
    """Get leave flow data if submitted."""
    state = LeaveFlowMemory.get(company_id, line_user_id)
    if state and state.get("state") == LeaveFlowState.SUBMITTED.value:
        return state.get("data")
    return None


def clear_leave_flow(company_id: int, line_user_id: str) -> None:
    """Clear leave flow state."""
    LeaveFlowMemory.delete(company_id, line_user_id)