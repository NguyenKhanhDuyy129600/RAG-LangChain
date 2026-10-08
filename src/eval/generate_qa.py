import hashlib
import json
from pathlib import Path
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel
from ingestion.config import Settings
from pipeline.retriever import get_all_documents, load_store

path = Path("src/golden_dataset/clinic_qa.jsonl")
pathSkip = Path("src/golden_dataset/clinic_qa_skip.jsonl")
path.parent.mkdir(parents=True, exist_ok=True)
pathSkip.parent.mkdir(parents=True, exist_ok=True)

SYSTEM_PROMPT = (
    "Tạo 1 cặp hỏi–đáp golden dataset (RAG phòng khám da liễu). Chỉ dùng thông tin trong chunk; không bịa. "
    "usable=true nếu chunk có ≥1 fact cụ thể (số liệu, tên công nghệ/liệu trình, tác dụng, bước, giờ, hotline…). "
    "Giờ mở cửa / hotline / tổng quan công nghệ đều đủ nếu có fact. "
    "usable=false chỉ khi header-only, mục lục, boilerplate hoặc không có fact → question=\"\", ground_truth=\"\", reason ngắn. "
    "Khi true: question tiếng Việt như khách hỏi (1 ý; nêu tên riêng nếu chunk có); "
    "ground_truth kiểm chứng được từ chunk; reason=\"\". Không viết 'theo chunk/context'."
)
MIN_CHUNK_CHAR = 80

class QAGeneration(BaseModel):
    usable: bool
    question: str
    ground_truth: str
    reason: str = ""


def datasetCall(context: str) -> QAGeneration:
    llm = ChatOpenAI(
        model=Settings.MEDIUM_LLM_MODEL,
        api_key=Settings.OPENAI_API_KEY,
    )
    structure_output = llm.with_structured_output(QAGeneration)
    return structure_output.invoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Chunk:\n{context}"),
        ]
    )


def append_pretty_json(file_path: Path, record: dict) -> None:
    with file_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def setgoldenData(context: str, question: str, ground_truth: str) -> None:
    record = {
        "context": context,
        "question": question,
        "ground_truth": ground_truth,
    }
    append_pretty_json(path, record)


def setgoldenSkipData(context: str, question: str, ground_truth: str, reason: str = "") -> None:
    record = {
        "context": context,
        "question": question,
        "reason": reason,
        "ground_truth": ground_truth,
    }
    append_pretty_json(pathSkip, record)

def pre_filter(chunks: list[object]) -> list[str]:
    chunks_filter_lenght = []
    chunks_filter_header = []
    for chunk in chunks:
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

def build_golden_dataset() -> None:
    seen = load_seen_question(path)
    store = load_store()
    chunks = get_all_documents(store)
    chunks_filtered = check_hash_dedup_context(pre_filter(chunks))
    print(f"chunks={len(chunks)} after_pre_dedup={len(chunks_filtered)}")
    print(f"seen_questions_from_file={len(seen)}")
    for chunk in chunks_filtered:
        result = datasetCall(chunk)
        if not result.usable :
            setgoldenSkipData(
                chunk, result.question, result.ground_truth, reason=result.reason
            )
            continue
        # Cùng logic với check_hash_dedup_question, nhưng 1 record + còn giữ context
        answer = result.ground_truth.strip()
        if len(answer) < 15:
            setgoldenSkipData(
                chunk, result.question, result.ground_truth, reason="too short"
            )
            continue
        kept = check_hash_dedup_question([result], seen)
        if not kept:
            print("skip dup question:", result.question[:60])
            continue
        setgoldenData(chunk, result.question, result.ground_truth)


 
def check_hash_dedup_context(chunks: list[str]) -> list[str]:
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
    """Lọc QA trùng question (exact). Truyền `seen` từ file để nhớ qua các lần chạy."""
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


if __name__ == "__main__":
    build_golden_dataset()
