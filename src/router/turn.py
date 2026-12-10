from datetime import date
import json
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from api.deps import PermissionCard, get_permission_card
from api.schemas import AskRequest
from router.schema import build_tool_schemas
from session_memory.store import get_session_history, append_message_session
from tools.registry import build_tools
from langchain_openai import ChatOpenAI
from ingestion.config import Settings
from router.validate import build_schema_lookup, validate_proposal
from router.prompts import SYSTEM_PROMPT

llm = ChatOpenAI(
    model=Settings.LLM_MODEL,
    api_key=Settings.OPENAI_API_KEY,
    temperature=Settings.TEMPERATURE,
    streaming=True,
)

def run_turn(
    question: str,
    history: list[dict],
    card: PermissionCard,
) -> dict:

    
    tools, stores = build_tools(card)
    schema = build_tool_schemas(tools)        # list[dict]
    schemas_by_name = build_schema_lookup(schema)
    tool_fns = {fn.__name__: fn for fn in tools}
    llm_with_tool = llm.bind_tools(schema, tool_choice="auto")
    ROLE_TO_MESSAGE = {"user": HumanMessage, "assistant": AIMessage}

    history_messages = [
        ROLE_TO_MESSAGE[item["role"]](content=item["content"])
        for item in history
    ]
    messages = [
            SystemMessage(content=SYSTEM_PROMPT.format(today=date.today().isoformat(), role=card.role.value)),
            *history_messages,
            HumanMessage(content=question),
        ]

    # 3C: vòng lặp tool-calling — mỗi vòng LLM đề xuất tool, code validate
    # + thực thi, gắn ToolMessage, rồi hỏi lại. Kết thúc khi model trả
    # text (không còn tool_calls) hoặc chạm MAX_TOOL_ROUNDS.
    MAX_TOOL_ROUNDS = 5
    citations: list[dict] = []
    seen_citations: set[tuple] = set()
    for round_no in range(MAX_TOOL_ROUNDS):
        response = llm_with_tool.invoke(messages)
        print(f"[debug] round={round_no} tool_calls={response.tool_calls}")

        if not response.tool_calls:
            return {"answer": response.content, "citations": citations}

        messages.append(response)                # AIMessage chứa tool_calls
        # Thứ tự bắt buộc: AIMessage(tool_calls) -> các ToolMessage
        # tương ứng (match bằng tool_call_id), mỗi call đúng 1 ToolMessage.
        for tool in response.tool_calls:
            ok, err = validate_proposal(tool, schemas_by_name)
            print(f"[debug] tool={tool['name']} args={tool['args']} valid={ok} err={err}")

            if ok:
                try:
                    fn = tool_fns[tool["name"]]
                    result = fn(**tool["args"])
                    if hasattr(result, "model_dump"):
                        result = result.model_dump()
                    tool_content = json.dumps(result, ensure_ascii=False, default=str)
                    _collect_citations(result, citations, seen_citations)
                except Exception as e:
                    # Tool crash không được làm sập turn — feed error
                    # lại cho model để nó tự phục hồi hoặc báo lỗi.
                    print(f"[debug] tool exception: {type(e).__name__}: {e}")
                    tool_content = json.dumps(
                        {"status": "error", "reason": f"{type(e).__name__}: {e}"},
                        ensure_ascii=False,
                    )
            else:
                tool_content = json.dumps({"error": err})
            print(f"[debug] tool result: {tool_content}")

            messages.append(ToolMessage(content=tool_content, tool_call_id=tool["id"]))

    # Hết vòng mà model vẫn đòi tool -> ép trả lời text bằng llm thường
    # (không bind tools) để tránh tool_call vô hạn.
    final = llm.invoke(messages)
    print(f"[debug] final tool_calls={final.tool_calls} content={final.content[:200]!r}")
    return {
        "answer": final.content or "Xin lỗi, tôi chưa xử lý được yêu cầu này.",
        "citations": citations,
    }


def _collect_citations(result: dict, citations: list[dict], seen: set[tuple]) -> None:
    """Pull citation entries out of a vector_search tool result.

    ``vector_search`` returns ``list_chunks`` with ``metadata.source`` /
    ``page`` and ``page_content``; other tools return plain records and
    contribute nothing.
    """
    if not isinstance(result, dict):
        return
    for ch in result.get("list_chunks") or []:
        meta = ch.get("metadata") or {}
        key = (meta.get("source"), meta.get("page"))
        if key in seen:
            continue
        seen.add(key)
        citations.append({
            "source": meta.get("source"),
            "page": meta.get("page"),
            "content": (ch.get("page_content") or "")[:300],
        })

if __name__ == "__main__":
    from session_memory.store import get_redis

    card = get_permission_card("3861827")
    ss_id = "ss_id2"
    get_redis().delete(f"session:{ss_id}:history")  # clear để test

    print("Chat mode (Ctrl+C hoặc 'exit' để thoát):")
    while True:
        try:
            question = input("You: ").strip()
            if not question or question.lower() in ("exit", "quit"):
                break
        except (EOFError, KeyboardInterrupt):
            break

        history = get_session_history(ss_id)
        result = run_turn(question, history, card)
        print(f"Bot: {result['answer']}")
        append_message_session(ss_id, question, result["answer"])