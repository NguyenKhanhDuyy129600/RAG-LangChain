"""Shared tool response types."""

from enum import Enum

from langchain_core.documents import Document
from pydantic import BaseModel


class Status(str, Enum):
    """Generic success/failure status for tool responses."""

    SUCCESS = "success"
    NOT_FOUND = "not_found"


class VectoreSearchResponse(BaseModel):
    """Payload returned by vector search tools."""

    list_chunks: list[Document]
    list_store: list[str]
    status: Status
