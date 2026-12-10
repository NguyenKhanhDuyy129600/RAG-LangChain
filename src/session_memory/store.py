"""Session memory (append-only, ordered) backed by Redis."""

from redis import Redis
from pydantic import BaseModel

from ingestion.config import Settings


_redis: Redis | None = None


def get_redis() -> Redis:
    """Return a single reused Redis client (connection pool is created once)."""
    global _redis
    if _redis is None:
        _redis = Redis.from_url(Settings.REDIS_URL, decode_responses=True)
    return _redis


class SessionMemoryRedis(BaseModel):
    role: str
    content: str


SESSION_TTL_SECONDS = 60 * 60 * 2  # 2 hours


def _session_key(session_id: str) -> str:
    return f"session:{session_id}:history"


def get_session_history(session_id: str) -> list[dict]:
    """Return the full message history for a session, in chronological order.

    Returns an empty list when Redis is unavailable — a degraded session
    is better than a crashed turn.
    """
    try:
        raw = get_redis().lrange(_session_key(session_id), 0, -1)
    except Exception as e:
        print(f"[session_memory] read failed: {e}")
        return []
    return [SessionMemoryRedis.model_validate_json(m).model_dump() for m in raw]


def append_message_session(session_id: str, user_msg: str, assistant_msg: str) -> None:
    """Append one (user, assistant) pair and refresh the TTL in a single pipeline."""
    key = _session_key(session_id)
    try:
        pipe = get_redis().pipeline()
        pipe.rpush(
            key,
            SessionMemoryRedis(role="user", content=user_msg).model_dump_json(),
            SessionMemoryRedis(role="assistant", content=assistant_msg).model_dump_json(),
        )
        pipe.ltrim(key, -10, -1)  # Keep only last 10 messages
        pipe.expire(key, SESSION_TTL_SECONDS)
        pipe.execute()
    except Exception as e:
        print(f"[session_memory] write failed: {e}")