"""Proposal validation — defense layer 2 for LLM tool calls.

Two checks per proposal:
1. The tool name must exist in the allowed schema set (built from the
   permission card, so tools outside the card are rejected here too).
2. The arguments must satisfy the tool's JSON Schema (required fields,
   types). Business-rule checks stay inside each tool (layer 3).
"""

import jsonschema
from collections.abc import Sequence


def build_schema_lookup(
    tool_schemas: Sequence[dict],
) -> dict[str, dict]:
    """Map tool name -> its parameters schema."""
    return {
        s["function"]["name"]: s["function"].get("parameters") or {}
        for s in tool_schemas
    }


def validate_proposal(
    tool_call: dict,
    schemas_by_name: dict[str, dict],
) -> tuple[bool, str | None]:
    """Validate one tool call against the allowed schema set.

    Returns:
        (True, None) when the proposal may be executed;
        (False, error_message) otherwise — the message is meant to be
        fed back to the LLM as a ToolMessage so it can recover.
    """
    name = tool_call["name"]
    args = tool_call.get("args") or {}

    schema = schemas_by_name.get(name)
    if schema is None:
        return False, f"Tool '{name}' not found"
    if not schema:
        return True, None

    try:
        jsonschema.validate(instance=args, schema=schema)
    except jsonschema.ValidationError as e:
        return False, e.message
    except jsonschema.SchemaError as e:
        return False, f"Invalid tool schema: {e.message}"

    return True, None


if __name__ == "__main__":
    from api.deps import get_permission_card
    from pipeline.retriever import llm
    from tools.registry import build_tools
    from router.schema import build_tool_schemas

    card = get_permission_card("3861827")
    tools, _ = build_tools(card)
    schema_tools = build_tool_schemas(tools)
    llm_with_tool = llm.bind_tools(schema_tools, tool_choice="auto")
    response = llm_with_tool.invoke("Giá cạo vôi răng bao nhiêu tiền?")
    print(response.tool_calls)
