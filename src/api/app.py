"""FastAPI application exposing the clinic RAG endpoints."""

from enum import Enum

from fastapi import Depends, FastAPI, HTTPException
from redis import Redis

from api.deps import PermissionCard, get_permission_card
from api.schemas import AskRequest, AskResponse
from ingestion.config import Settings
from pipeline.cache import check_cacheRedis
from pipeline.retriever import get_all_documents, get_retriever, load_store
from pipeline.service import answer_query

app = FastAPI()


class CollectionName(Enum):
    USER_STORE = "user_store"
    RECEPTIONIST_STORE = "receptionist_store"


# Load the store once at import time; uvicorn imports the module once per
# process, so every /ask request reuses these objects.
store = load_store(CollectionName.USER_STORE.value)
vector_retriever = get_retriever(store)
all_docs = get_all_documents(store)


@app.get("/health")
def health() -> dict[str, str]:
    """Return a lightweight liveness response."""
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(
    request: AskRequest,
    card: PermissionCard = Depends(get_permission_card),
) -> AskResponse:
    """Answer a user question using the cached RAG pipeline."""
    try:
        result = answer_query(request.question, all_docs, vector_retriever)
    except Exception as e:
        print(f"ask failed: {e}")  # Keep the real error visible for debugging.
        raise HTTPException(status_code=503, detail="LLM service unavailable")

    if result is None:
        raise HTTPException(status_code=503, detail="No answer produced")

    return AskResponse(
        answer=result.rag_result.answer,
        citations=result.rag_result.citations,
        cached=result.cached,
    )


@app.get("/ready")
def ready() -> dict[str, str]:
    """Check that documents, Redis, and LLM settings are available."""
    collection_name = "user_store"
    store = load_store(collection_name)
    load_docs = get_all_documents(store)
    redis_ready = Redis.from_url(Settings.REDIS_URL).ping()  # type: ignore[arg-type]
    if len(load_docs) > 0 and redis_ready and Settings.LLM_MODEL and Settings.OPENAI_API_KEY:
        return {"status": "ready"}

    detail = []
    if len(load_docs) == 0:
        detail.append("No documents loaded")
    if not redis_ready:
        detail.append("Cache not ready")
    if not Settings.LLM_MODEL:
        detail.append("LLM model not set")
    if not Settings.OPENAI_API_KEY:
        detail.append("OpenAI API key not set")
    raise HTTPException(status_code=503, detail=", ".join(detail))
