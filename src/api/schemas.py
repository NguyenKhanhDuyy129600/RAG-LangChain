"""Request/response schemas for the RAG API."""

from pydantic import BaseModel


class AskRequest(BaseModel):
    """Inbound question payload."""

    question: str
    session_id: str


class AskResponse(BaseModel):
    """Outbound answer payload."""

    answer: str
    citations: list[dict]
    cached: bool
