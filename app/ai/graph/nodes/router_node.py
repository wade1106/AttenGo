"""Capability router node."""
from typing import Dict, Any, Literal

from app.ai.graph.state import AgentState
from app.ai.graph.nodes.leave_flow_node import is_in_leave_flow
from app.core.config import get_settings


def router_node(state: AgentState) -> Literal["attendance", "leave", "faq", "greeting", "error"]:
    """Route to appropriate capability based on intent.

    Returns the name of the next node to execute.
    """
    company_id = state["company_id"]
    line_user_id = state["line_user_id"]
    intent = state.get("intent", "unknown")

    # Check if user is already in leave flow
    if is_in_leave_flow(company_id, line_user_id):
        return "leave"

    routing_map = {
        "check_in": "attendance",
        "leave_request": "leave",
        "faq_query": "faq",
        "greeting": "greeting",
        "unknown": "faq",  # Try FAQ for unknown intents
    }

    return routing_map.get(intent, "error")


def attendance_node(state: AgentState) -> Dict[str, Any]:
    """Handle attendance (check-in/out) intent by sending LIFF URL."""
    settings = get_settings()
    liff_id = settings.liff_id
    company_id = state.get("company_id")
    if liff_id:
        liff_url = f"https://liff.line.me/{liff_id}?company_id={company_id}"
        response = f"請點擊以下連結開啟打卡頁面：\n{liff_url}"
    else:
        response = "打卡功能尚未設定，請聯絡管理者。"
    return {"response": response}


def greeting_node(state: AgentState) -> Dict[str, Any]:
    """Handle greeting intent."""
    greetings = [
        "您好！我是 AttenGo 智能助理。我可以幫您：\n"
        "• 打卡考勤（輸入「打卡」開啟）\n"
        "• 請假申請（輸入「請假」開始）\n"
        "• 公司知識問答（直接提問）\n"
        "請問需要什麼協助？",
    ]
    import random
    return {"response": random.choice(greetings)}


def error_node(state: AgentState) -> Dict[str, Any]:
    """Handle errors and unknown intents."""
    error_message = (
        "抱歉，我沒有理解您的意思。\n\n"
        "我可以幫您：\n"
        "• 打卡：請說「打卡」\n"
        "• 請假：請說「請假」\n"
        "• 查詢公司資訊：直接提問\n\n"
        "請問您想做什麼呢？"
    )

    # Log error if present
    error = state.get("error")
    if error:
        print(f"Agent error: {error}")

    return {"response": error_message}