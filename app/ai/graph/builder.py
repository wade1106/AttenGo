"""LangGraph builder."""
from functools import lru_cache
from typing import Dict, Any

from langgraph.graph import StateGraph, END

from app.ai.graph.state import AgentState
from app.ai.graph.nodes.intent_node import intent_node
from app.ai.graph.nodes.router_node import router_node, greeting_node, error_node, attendance_node
from app.ai.graph.nodes.leave_flow_node import leave_flow_node
from app.ai.graph.nodes.faq_node import faq_node


def create_orchestrator_graph() -> StateGraph:
    """Create the main LangGraph orchestrator."""

    # Initialize graph with state
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("intent", intent_node)
    workflow.add_node("attendance", attendance_node)
    workflow.add_node("greeting", greeting_node)
    workflow.add_node("error", error_node)
    workflow.add_node("leave_flow", leave_flow_node)
    workflow.add_node("faq", faq_node)

    # Add edges
    workflow.set_entry_point("intent")

    # Conditional routing from intent
    workflow.add_conditional_edges(
        "intent",
        router_node,
        {
            "attendance": "attendance",
            "leave": "leave_flow",
            "faq": "faq",
            "greeting": "greeting",
            "error": "error",
        }
    )

    # Attendance returns to end
    workflow.add_edge("attendance", END)

    # Leave flow returns to end
    workflow.add_edge("leave_flow", END)

    # FAQ returns to end
    workflow.add_edge("faq", END)

    # Terminal nodes
    workflow.add_edge("greeting", END)
    workflow.add_edge("error", END)

    return workflow.compile()


@lru_cache()
def get_orchestrator_graph():
    """Get cached graph instance."""
    return create_orchestrator_graph()