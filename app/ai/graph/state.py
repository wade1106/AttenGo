"""LangGraph state definitions."""
from typing import TypedDict, Optional, Dict, Any


class AgentState(TypedDict):
    """Main agent state."""""
    # Identifiers
    company_id: int
    line_user_id: str

    # Input
    event_type: str
    message: str
    message_type: Optional[str]
    postback: Optional[Dict[str, Any]]
    timestamp: int

    # Processing
    intent: Optional[str]
    context: Dict[str, Any]

    # Output
    response: Optional[str]
    error: Optional[str]