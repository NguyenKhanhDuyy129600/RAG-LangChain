"""Application settings loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_PROJECT_ROOT / ".env")


def _resolve_path(raw: str | None, default: str) -> str:
    """Resolve a path relative to the project root when not absolute."""
    value = raw or default
    path = Path(value)
    if path.is_absolute():
        return str(path)
    return str(_PROJECT_ROOT / path)


class Settings:
    """Central configuration for models, storage, and external services."""

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")
    EMBEDDINGS_MODEL = os.getenv("EMBEDDINGS_MODEL")
    LLM_MODEL = os.getenv("LLM_MODEL")
    MEDIUM_LLM_MODEL = os.getenv("MEDIUM_LLM_MODEL")
    CHROMA_PERSIST_DIR = _resolve_path(os.getenv("CHROMA_PERSIST_DIR"), "chroma_db")
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP"))
    TOP_K = int(os.getenv("TOP_K", "5"))
    RETRIEVE_K = int(os.getenv("RETRIEVE_K", "12"))
    RERANK_TOP_N = int(os.getenv("RERANK_TOP_N", "5"))
    LLAMA_CLOUD_API_KEY = os.getenv("LLAMA_CLOUD_API_KEY")
    TEMPERATURE = float(os.getenv("TEMPERATURE"))
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    REDIS_URL = os.getenv("REDIS_URL")
    RECEPTIONIST_TOKEN = os.getenv("RECEPTIONIST_TOKEN")


if __name__ == "__main__":
    print(Settings.CHROMA_PERSIST_DIR, Settings.RETRIEVE_K, Settings.RERANK_TOP_N)
