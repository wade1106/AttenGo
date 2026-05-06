"""Short-term memory for conversation state."""
from typing import Optional, Dict, Any
from app.core.redis import redis_client


class ShortMemory:
    """Redis-based short-term memory for conversation state."""

    @staticmethod
    def get_state_key(company_id: int, line_user_id: str, flow_type: str = "conversation") -> str:
        """Generate Redis key for state storage."""
        return f"{flow_type}:{company_id}:{line_user_id}"

    @classmethod
    def get(cls, company_id: int, line_user_id: str, flow_type: str = "conversation") -> Optional[Dict[str, Any]]:
        """Get conversation state from Redis."""
        key = cls.get_state_key(company_id, line_user_id, flow_type)
        return redis_client.get_json(key)

    @classmethod
    def set(
        cls,
        company_id: int,
        line_user_id: str,
        state: Dict[str, Any],
        ttl: int = 1800,  # 30 minutes default
        flow_type: str = "conversation"
    ) -> bool:
        """Set conversation state in Redis with TTL."""
        key = cls.get_state_key(company_id, line_user_id, flow_type)
        return redis_client.set_json(key, state, ttl)

    @classmethod
    def delete(cls, company_id: int, line_user_id: str, flow_type: str = "conversation") -> bool:
        """Delete conversation state."""
        key = cls.get_state_key(company_id, line_user_id, flow_type)
        return redis_client.delete(key)

    @classmethod
    def exists(cls, company_id: int, line_user_id: str, flow_type: str = "conversation") -> bool:
        """Check if conversation state exists."""
        key = cls.get_state_key(company_id, line_user_id, flow_type)
        return redis_client.exists(key)


# Leave flow specific helpers
class LeaveFlowMemory:
    """Memory helpers for leave request flow."""

    FLOW_TYPE = "leave_flow"

    @classmethod
    def get(cls, company_id: int, line_user_id: str) -> Optional[Dict[str, Any]]:
        """Get leave flow state."""
        return ShortMemory.get(company_id, line_user_id, cls.FLOW_TYPE)

    @classmethod
    def set(cls, company_id: int, line_user_id: str, state: Dict[str, Any], ttl: int = 1800) -> bool:
        """Set leave flow state (default TTL 30 minutes)."""
        return ShortMemory.set(company_id, line_user_id, state, ttl, cls.FLOW_TYPE)

    @classmethod
    def delete(cls, company_id: int, line_user_id: str) -> bool:
        """Delete leave flow state."""
        return ShortMemory.delete(company_id, line_user_id, cls.FLOW_TYPE)