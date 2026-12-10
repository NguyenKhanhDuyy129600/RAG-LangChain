from collections.abc import Callable
from langchain_core.utils.function_calling import convert_to_openai_tool

from tools.registry import build_tools

def build_tool_schemas(tools: list[Callable]) -> list[dict]:
    """Return OpenAI-format tool specs, ready for llm.bind_tools()."""
    return [convert_to_openai_tool(fn) for fn in tools]


if __name__ == "__main__":
    from api.deps import get_permission_card

    card = get_permission_card("3861827")
    tools, stores = build_tools(card)

    schema_tools = build_tool_schemas(tools)        
    print(schema_tools)