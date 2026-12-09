"""LLM answer generation with structured citations."""

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from ingestion.config import Settings


class RagAnswer(BaseModel):
    """Structured answer returned by the generator."""

    answer: str
    citations: list[int]


def build_context(docs: list[Document]) -> str:
    """Format retrieved documents as numbered context blocks."""
    parts = []
    for i, doc in enumerate(docs, start=1):
        parts.append(f"[id={i}]\n{doc.page_content}")
    return "\n\n".join(parts)


def ask(result_hybrid: list[Document], query: str) -> RagAnswer:
    """Generate a grounded answer for ``query`` from retrieved documents.

    Args:
        result_hybrid: Reranked documents used as context.
        query: User question.

    Returns:
        A ``RagAnswer`` with the answer text and validated citation IDs.
    """
    context = build_context(result_hybrid)
    llm = ChatOpenAI(
        model=Settings.LLM_MODEL,
        api_key=Settings.OPENAI_API_KEY,
        temperature=Settings.TEMPERATURE,
        streaming=False,
    )
    system = (
        "Bạn là một trợ lý AI có nhiệm vụ: đưa câu trả lời BÁM SÁT, KHÔNG LAN MAN dựa vào thông tin có trong tài liệu được cung cấp.\n"
        "CÁC QUY TẮC BẮT BUỘC:\n"
        "1. Chỉ sử dụng thông tin từ context. Cho phép suy luận gần nghĩa, tuyệt đối KHÔNG tự sáng tạo thực tế (fact).\n"
        "2. Nếu context không có thông tin để trả lời, gán field 'answer' = 'Tôi không tìm thấy thông tin này trong tài liệu.' và 'citations' = [].\n"
        "3. Field 'citations' chỉ chứa danh sách các số nguyên ID lấy từ [id=...] tương ứng với đoạn context bạn đã dùng để tạo câu trả lời.\n"
        "4. Phải trả về đúng theo schema JSON đã quy định."
    )
    structure_output = llm.with_structured_output(RagAnswer)
    response = structure_output.invoke(
        [
            SystemMessage(content=system),
            HumanMessage(content=f"Context:\n{context}\n\nQuestion: {query}"),
        ]
    )
    kept_citations = []
    for index_citations in response.citations:
        if 1 <= index_citations <= len(result_hybrid):
            kept_citations.append(index_citations)
    response.citations = kept_citations
    return response


if __name__ == "__main__":
    docs = [
        Document(
            page_content="Xin chào! Rất vui được hỗ trợ bạn.",
        ),
        Document(
            page_content="Ngôn ngữ lập trình Python rất phổ biến trong AI.",
        ),
        Document(
            page_content="LangChain giúp kết nối các LLM với dữ liệu riêng của bạn.",
        )
    ]
    query = "LangChain có vai trò gì?"
    print(ask(docs, query))
