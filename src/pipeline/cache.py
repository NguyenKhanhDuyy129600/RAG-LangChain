"""Redis-backed answer cache using embedding similarity."""

import json

import numpy as np
from langchain_ollama import OllamaEmbeddings
from pydantic import BaseModel
from redis import Redis

from ingestion.config import Settings


class RagRedis(BaseModel):
    """Cached answer payload stored in Redis."""

    query: str
    answer: str
    vector: list[float]


def check_cacheRedis(query: str, threshold: float = 0.95) -> str | None:
    """Return a cached answer when its embedding is similar enough.

    Args:
        query: User question to look up.
        threshold: Minimum cosine similarity required for a cache hit.

    Returns:
        The cached answer string, or None when no entry exceeds the threshold.
    """
    best_score = -1
    closest_miss = -1
    best_answer = None
    client = OllamaEmbeddings(
        base_url=Settings.OLLAMA_BASE_URL,
        model=Settings.EMBEDDINGS_MODEL
    )
    vectorUser = client.embed_query(query)
    r = Redis.from_url(Settings.REDIS_URL)
    namekeys = r.keys("cacheAnswer:*")
    for namekey in namekeys:
        raw = r.get(namekey)
        data = json.loads(raw)
        vectorRedis = data["vector"]
        similarity = np.dot(vectorUser, vectorRedis) / (np.linalg.norm(vectorUser) * np.linalg.norm(vectorRedis))
        if similarity > threshold and similarity > best_score:
            best_score = similarity
            best_answer = data["answer"]
        elif similarity <= threshold and similarity > closest_miss:
            closest_miss = similarity
    print(f"Best score:{best_score}")
    print(f"Low score:{closest_miss}")
    return best_answer


def setRedis(query: str, answer: str) -> list[float]:
    """Store an answer and its query embedding in Redis.

    Args:
        query: User question that produced the answer.
        answer: Generated answer to cache.

    Returns:
        The query embedding vector that was stored.
    """
    client = OllamaEmbeddings(
        base_url=Settings.OLLAMA_BASE_URL,
        model=Settings.EMBEDDINGS_MODEL
    )
    vectorUser = client.embed_query(query)
    r = Redis.from_url(Settings.REDIS_URL)
    i = r.incr("cacheIncr:next_id")
    payload = {"query": query, "answer": answer, "vector": vectorUser}
    r.set(f"cacheAnswer:{i}", json.dumps(payload), ex=86400)
    return vectorUser
