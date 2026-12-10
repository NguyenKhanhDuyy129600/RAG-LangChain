"""Tool registry: builds the LLM-visible tool set from a PermissionCard.

Each factory receives the card and returns a callable whose signature
contains only the parameters the LLM is allowed to fill. Parameters that
come from permissions/system state (e.g. store list) are bound inside
the wrapper so the LLM never sees them.
"""

from collections.abc import Callable

from api.deps import PermissionCard
from tools.book_appointment import book_appointment
from tools.cancel_appointment import cancel_appointment
from tools.check_availability import check_availability
from tools.confirm_appointment import confirm_appointment
from tools.lookup_appointment import lookup_appointment
from tools.reschedule_appointment import reschedule_appointment
from tools.lookup_service import lookup_service
from tools.vector_search import vector_search


_VECTOR_SEARCH_DOC = """Search the clinic knowledge base for information such as services,
prices, policies, and procedures, and return the most relevant chunks
with citations. This is the default tool for general questions.

Args:
    question: The customer question or topic to look up.
"""


def _make_vector_search(card: PermissionCard) -> Callable:
    """Wrap vector_search with the store list bound from the permission card."""

    def _vector_search(question: str):
        return vector_search(question, card.stores)

    _vector_search.__name__ = "vector_search"
    _vector_search.__doc__ = _VECTOR_SEARCH_DOC
    return _vector_search


TOOL_FACTORIES: dict[str, Callable[[PermissionCard], Callable]] = {
    "vector_search": _make_vector_search,
    "lookup_service": lambda card: lookup_service,
    "check_availability": lambda card: check_availability,
    "book_appointment": lambda card: book_appointment,
    "lookup_appointment": lambda card: lookup_appointment,
    "confirm_appointment": lambda card: confirm_appointment,
    "cancel_appointment": lambda card: cancel_appointment,
    "reschedule_appointment": lambda card: reschedule_appointment,
}


def build_tools(card: PermissionCard) -> tuple[list[Callable], list[str]]:
    """Return (LLM-callable tools, allowed stores) for the given card.

    Only tools listed in ``card.tools`` are included — the card is the
    single source of truth for permissions.
    """
    tools = [TOOL_FACTORIES[name](card) for name in card.tools]
    return tools, card.stores

if __name__ == "__main__":
    # Example usage
    from api.deps import PermissionCard, Role, get_permission_card
    
    # Get permission card (this would normally come from FastAPI dependency)
    card = get_permission_card("3861827")
    
    # Build tools
    tools, allowed_stores = build_tools(card)
    
    print(f"Allowed stores: {allowed_stores}")
    print(f"Available tools: {[tool.__name__ for tool in tools]}")
