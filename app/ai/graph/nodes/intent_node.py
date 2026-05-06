"""Intent detection node."""
import re
from typing import Dict, Any, Literal

from pydantic import BaseModel, Field

from app.ai.graph.state import AgentState
from app.core.ai_config import get_llm


class IntentOutput(BaseModel):
    """Structured intent output."""
    intent: Literal[
        "check_in",           # 打卡相關
        "leave_request",      # 請假申請
        "faq_query",          # FAQ 問答
        "greeting",           # 問候
        "unknown"             # 未知意圖
    ] = Field(description="The detected intent of the user message")
    confidence: float = Field(description="Confidence score 0.0-1.0")


# Keyword patterns for fast intent detection
KEYWORD_PATTERNS = {
    "check_in": [r"打卡", r"上班", r"下班", r"外出", r"返回", r"簽到"],
    "leave_request": [r"請假", r"休假", r"年假", r"病假", r"事假", r"特休"],
    "faq_query": [r"怎麼", r"如何", r"什麼", r"誰", r"哪裡", r"什麼時候", r"多少"],
    "greeting": [r"嗨", r"哈囉", r"你好", r"您好", r"早安", r"午安", r"晚安", r"Hi", r"Hello"],
}


def detect_intent_by_keyword(message: str) -> tuple[str, float]:
    """Detect intent using keyword matching.

    Returns:
        Tuple of (intent, confidence)
    """
    message = message.lower()

    for intent, patterns in KEYWORD_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, message):
                return intent, 0.9

    return "unknown", 0.0


def intent_node(state: AgentState) -> Dict[str, Any]:
    """Detect intent from user message.

    First tries keyword matching for fast response, then falls back to LLM.
    """
    message = state.get("message", "")

    # Try keyword matching first
    intent, confidence = detect_intent_by_keyword(message)

    if intent != "unknown" and confidence > 0.8:
        return {
            "intent": intent,
            "context": {**state.get("context", {}), "intent_confidence": confidence}
        }

    # Fall back to LLM for unknown intents
    try:
        llm = get_llm().with_retry(stop_after_attempt=2)
        structured_llm = llm.with_structured_output(IntentOutput)

        prompt = f"""Analyze the following user message and determine the intent.

Message: "{message}"

Possible intents:
- check_in: User wants to clock in/out or related attendance actions (打卡, 上班, 下班, etc.)
- leave_request: User wants to request leave or vacation (請假, 休假, etc.)
- faq_query: User is asking a question about company policies or information
- greeting: User is greeting the bot
- unknown: None of the above

Respond with the intent and confidence score."""

        result = structured_llm.invoke(prompt)
        return {
            "intent": result.intent,
            "context": {**state.get("context", {}), "intent_confidence": result.confidence}
        }

    except Exception as e:
        # Fallback to unknown on error
        return {
            "intent": "unknown",
            "context": {**state.get("context", {}), "intent_confidence": 0.0, "error": str(e)}
        }