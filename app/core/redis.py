"""Redis connection and utility functions."""
import json
from typing import Any, Optional, Union

import redis
from redis.exceptions import RedisError

from app.core.config import get_settings

settings = get_settings()

# Redis client singleton
_redis_client: Optional[redis.Redis] = None


def get_redis() -> redis.Redis:
    """Get or create Redis client singleton."""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis.from_url(
            settings.redis_url,
            decode_responses=True,
        )
    return _redis_client


class RedisClient:
    """Redis client wrapper with common operations."""

    def __init__(self) -> None:
        self.client = get_redis()

    def get(self, key: str) -> Optional[str]:
        """Get string value by key."""
        try:
            return self.client.get(key)
        except RedisError:
            return None

    def set(
        self,
        key: str,
        value: Union[str, bytes],
        ttl: Optional[int] = None
    ) -> bool:
        """Set string value with optional TTL (seconds)."""
        try:
            return self.client.set(key, value, ex=ttl)
        except RedisError:
            return False

    def delete(self, key: str) -> bool:
        """Delete key."""
        try:
            return bool(self.client.delete(key))
        except RedisError:
            return False

    def exists(self, key: str) -> bool:
        """Check if key exists."""
        try:
            return bool(self.client.exists(key))
        except RedisError:
            return False

    def get_json(self, key: str) -> Optional[Any]:
        """Get and parse JSON value."""
        value = self.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return None

    def set_json(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """Set JSON-serializable value."""
        try:
            return self.set(key, json.dumps(value), ttl)
        except (TypeError, ValueError):
            return False

    def set_add(self, key: str, *values: str) -> int:
        """Add members to set."""
        try:
            return self.client.sadd(key, *values)
        except RedisError:
            return 0

    def set_members(self, key: str) -> set:
        """Get all members of set."""
        try:
            return {m.decode() if isinstance(m, bytes) else m for m in self.client.smembers(key)}
        except RedisError:
            return set()


# Global Redis client instance
redis_client = RedisClient()


# Helper functions for idempotency checks
def is_message_processed(message_id: str) -> bool:
    """Check if a LINE message has already been processed."""
    return redis_client.exists(f"processed_messages:{message_id}")


def mark_message_processed(message_id: str, ttl: int = 86400) -> bool:
    """Mark a LINE message as processed with TTL (default 24h)."""
    return redis_client.set(f"processed_messages:{message_id}", "1", ttl)
