from fastapi import Depends, FastAPI, HTTPException
from ingestion.config import Settings
from redis import Redis
from api.deps import PermissionCard, get_permission_card
from pipeline.retriever import (
    get_all_documents,
    get_retriever,
    load_store,
)
from pipeline.service import answer_query
from pipeline.cache import check_cacheRedis
from .schemas import AskResponse, AskRequest

app = FastAPI()

# Load store 1 lần lúc module import (uvicorn chỉ import 1 lần/process).
# Mỗi request /ask tái sử dụng all_docs + vector_retriever này.
store = load_store()
vector_retriever = get_retriever(store)
all_docs = get_all_documents(store)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(
    request: AskRequest,
    card: PermissionCard = Depends(get_permission_card)
    ) -> AskResponse:
    try:
        result = answer_query(request.question, all_docs, vector_retriever)
    except Exception as e:
        print(f"ask failed: {e}")                      # log lỗi thật để debug
        raise HTTPException(status_code=503, detail="LLM service unavailable")
    
    if result is None:
        raise HTTPException(status_code=503, detail="No answer produced")
    
    return AskResponse(
        answer=result.rag_result.answer,
        citations=result.rag_result.citations,
        cached=result.cached,
    )

@app.get("/ready")
def ready():
    store = load_store()
    load_docs = get_all_documents(store)
    if len(load_docs) > 0 and Redis.from_url(Settings.REDIS_URL).ping() and Settings.LLM_MODEL and Settings.OPENAI_API_KEY:  # type: ignore[arg-type]
        return {"status": "ready"}
    detail = []
    if len(load_docs) == 0:
        detail.append("No documents loaded")
    if not Redis.from_url(Settings.REDIS_URL).ping():   # True nếu Redis sống, False/exception nếu chết  # type: ignore[arg-type]
        detail.append("Cache not ready")
    if not Settings.LLM_MODEL:
        detail.append("LLM model not set")
    if not Settings.OPENAI_API_KEY:
        detail.append("OpenAI API key not set")
    raise HTTPException(status_code=503, detail=", ".join(detail))
