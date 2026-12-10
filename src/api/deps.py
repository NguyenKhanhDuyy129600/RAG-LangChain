"""FastAPI dependencies for role-based access control."""

from enum import Enum

from fastapi import Header, HTTPException
from pydantic import BaseModel

from ingestion.config import Settings


class Role(str, Enum):
    CUSTOMER = "customer"
    RECEPTIONIST = "receptionist"


CUSTOMER_TOOLS = [
    "vector_search",
    "lookup_service",
    "check_availability",
    "book_appointment",
]
RECEPTIONIST_ONLY_TOOLS = [
    "lookup_appointment",
    "confirm_appointment",
    "cancel_appointment",
    "reschedule_appointment",
]


class PermissionCard(BaseModel):
    """Resolved permissions for the current request."""

    role: Role
    stores: list[str]
    tools: list[str]


def check_token_valid(x_token: str) -> bool:
    """Return True when the token matches the receptionist secret."""
    return x_token == Settings.RECEPTIONIST_TOKEN


def get_permission_card(x_token: str | None = Header(default=None)) -> PermissionCard:
    """Build a permission card from the optional ``X-Token`` header.

    Missing token -> customer scope. Valid receptionist token -> expanded
    scope. Any other token -> 401.
    """
    if not x_token:
        return PermissionCard(
            role=Role.CUSTOMER,
            stores=["user_store"],
            tools=CUSTOMER_TOOLS,
        )
    if check_token_valid(x_token):
        return PermissionCard(
            role=Role.RECEPTIONIST,
            stores=["receptionist_store", "user_store"],
            tools=CUSTOMER_TOOLS + RECEPTIONIST_ONLY_TOOLS,
        )

    raise HTTPException(status_code=401, detail="Invalid token")


if __name__ == "__main__":
    print(get_permission_card())
