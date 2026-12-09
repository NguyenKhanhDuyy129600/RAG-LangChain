"""Generate golden QA pairs from retrieved chunks for RAG evaluation."""

import hashlib
import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, SecretStr

from ingestion.config import Settings
from pipeline.retriever import get_all_documents, load_store

path = Path("src/golden_dataset/clinic_qa.jsonl")
pathSkip = Path("src/golden_dataset/clinic_qa_skip.jsonl")
path.parent.mkdir(parents=True, exist_ok=True)
pathSkip.parent.mkdir(parents=True, exist_ok=True)

SYSTEM_PROMPT = (
   """Tạo 1 cặp hỏi–đáp golden dataset (RAG nha khoa). Chỉ dùng thông tin trong chunk; không bịa.
usable=true nếu chunk có ≥1 fact cụ thể thuộc nội dung dịch vụ/nghiệp vụ (số liệu, tên công nghệ/liệu trình, tác dụng, bước, giờ, hotline…). Giờ mở cửa / hotline / tổng quan công nghệ đều đủ nếu có fact.
usable=false khi: header-only, mục lục, boilerplate, không có fact, hoặc fact duy nhất là thông tin về chính tài liệu (mã tài liệu, phiên bản, ngày hiệu lực, người phê duyệt) → question="", ground_truth="", reason ngắn.
Khi true, question phải thỏa tất cả:
- Tiếng Việt, như khách hàng CHƯA ĐỌC tài liệu này tự hỏi; 1 ý duy nhất; nêu tên riêng (dịch vụ, công nghệ, bác sĩ, cơ sở) nếu chunk có.
- Tự đứng được một mình: không viết 'theo chunk/context/tài liệu'.
- KHÔNG chứa đáp án: không đưa con số, giá, thời gian hay fact đang được hỏi vào trong câu hỏi.
- Diễn đạt bằng lời khách, không bê nguyên văn cụm từ chuyên môn trong chunk (trừ tên riêng).
- Không phải câu hỏi có/không; không hỏi chung chung thiếu đối tượng cụ thể.
Khi true, ground_truth phải thỏa:
- Là câu trả lời ngắn, đầy đủ đúng các fact cần thiết, kiểm chứng được từ chunk.
- Mọi số liệu chép NGUYÊN VĂN từ chunk: không làm tròn, không đổi đơn vị, không tự tính toán thêm.
reason="" 
"""
)
MIN_CHUNK_CHAR = 80


class QAGeneration(BaseModel):
    """Structured LLM output: whether the chunk is usable, plus the QA pair."""

    usable: bool
    question: str
    ground_truth: str
    reason: str = ""


def datasetCall(context: str) -> QAGeneration:
    """Send one chunk to the LLM and get a QAGeneration back."""
    model = Settings.MEDIUM_LLM_MODEL
    api_key = Settings.OPENAI_API_KEY
    if not model or not api_key:
        raise ValueError("Thiếu MEDIUM_LLM_MODEL hoặc OPENAI_API_KEY trong .env")

    llm = ChatOpenAI(
        model=model,
        api_key=SecretStr(api_key),
    )
    structure_output = llm.with_structured_output(QAGeneration)
    result = structure_output.invoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Chunk:\n{context}"),
        ]
    )
    if not isinstance(result, QAGeneration):
        raise TypeError(f"LLM trả về kiểu không mong đợi: {type(result)}")
    return result


def append_pretty_json(file_path: Path, record: dict) -> None:
    """Append one JSON record as a single line (JSONL format)."""
    with file_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def setgoldenData(context: str, question: str, ground_truth: str) -> None:
    """Append a usable QA pair to the golden dataset file."""
    record = {
        "context": context,
        "question": question,
        "ground_truth": ground_truth,
    }
    append_pretty_json(path, record)


def setgoldenSkipData(context: str, question: str, ground_truth: str, reason: str = "") -> None:
    """Append a skipped (unusable) chunk record to the skip file."""
    record = {
        "context": context,
        "question": question,
        "reason": reason,
        "ground_truth": ground_truth,
    }
    append_pretty_json(pathSkip, record)


def pre_filter(chunks: list[Document]) -> list[str]:
    """Drop chunks that are too short, header-only, or SQL catalog dumps."""
    chunks_filter_lenght = []
    chunks_filter_header = []
    for chunk in chunks:
        # Skip SQL catalog chunks: their context is a synthetic serialization,
        # not a natural document, so they are not valid golden retrieval cases.
        if chunk.metadata.get("block_type") == "sql_catalog":
            continue
        context = chunk.page_content
        if len(context.strip()) >= MIN_CHUNK_CHAR:
            chunks_filter_lenght.append(context)
    for content in chunks_filter_lenght:
        all_content = content.splitlines()
        body_content = [
            all_c for all_c in all_content
            if all_c.strip() and not all_c.strip().startswith("#")
        ]
        body = "\n".join(body_content)
        if len(body) < 20:
            continue
        chunks_filter_header.append(content)
    return chunks_filter_header


def check_hash_dedup_context(chunks: list[str]) -> list[str]:
    """Remove duplicate chunk contents by SHA-256 hash, keep first occurrence."""
    seen: set[str] = set()
    was_unique: list[str] = []
    for chunk in chunks:
        h = hashlib.sha256(chunk.strip().encode("utf-8")).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        was_unique.append(chunk)
    return was_unique


def load_seen_question(file_path: Path) -> set[str]:
    """Load SHA-256 hashes of questions already in the golden file (resume-safe)."""
    seen: set[str] = set()
    if not file_path.exists() or file_path.stat().st_size == 0:
        return seen
    text = file_path.read_text(encoding="utf-8").strip()
    decoder = json.JSONDecoder()
    idx = 0
    while idx < len(text):
        obj, end = decoder.raw_decode(text, idx)
        q = obj.get("question", "").strip()
        if q:
            seen.add(hashlib.sha256(q.encode("utf-8")).hexdigest())
        idx = end
        while idx < len(text) and text[idx].isspace():
            idx += 1
    return seen


def check_hash_dedup_question(
    outputs_of_LLM: list[QAGeneration],
    seen: set[str] | None = None,
) -> list[QAGeneration]:
    """Filter out QA pairs whose question was already seen (exact match)."""
    if seen is None:
        seen = load_seen_question(path)
    was_unique: list[QAGeneration] = []
    for output in outputs_of_LLM:
        if not output.usable:
            continue
        h = hashlib.sha256(output.question.strip().encode("utf-8")).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        was_unique.append(output)
    return was_unique


def build_golden_dataset() -> None:
    """Main entry: iterate store chunks, generate QA pairs, dedup, write JSONL."""
    seen = load_seen_question(path)
    store = load_store()
    chunks = get_all_documents(store)
    chunks_filtered = check_hash_dedup_context(pre_filter(chunks))
    print(f"chunks={len(chunks)} after_pre_dedup={len(chunks_filtered)}")
    print(f"seen_questions_from_file={len(seen)}")
    for chunk in chunks_filtered:
        result = datasetCall(chunk)
        if not result.usable:
            setgoldenSkipData(
                chunk, result.question, result.ground_truth, reason=result.reason
            )
            continue
        # The LLM already decided usable; only reject empty question/GT.
        # Short answers like "10 năm" are still valid, so no length check here.
        if not result.question.strip() or not result.ground_truth.strip():
            setgoldenSkipData(
                chunk, result.question, result.ground_truth,
                reason="empty question/ground_truth",
            )
            continue
        kept = check_hash_dedup_question([result], seen)
        if not kept:
            print("skip dup question:", result.question[:60])
            continue
        setgoldenData(chunk, result.question, result.ground_truth)


if __name__ == "__main__":
    build_golden_dataset()
