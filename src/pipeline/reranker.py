"""Cohere-based reranking for retrieved documents."""

import cohere
from langchain_core.documents import Document

from ingestion.config import Settings


def reranker(
    docs: list[Document],
    query: str,
    top_n: int | None = None,
) -> list[Document]:
    """Rerank ``docs`` for ``query`` and return the top ``top_n``.

    Args:
        docs: Candidate documents from hybrid retrieval.
        query: User question used for relevance scoring.
        top_n: Number of documents to keep. Defaults to ``RERANK_TOP_N``.

    Returns:
        The reranked document list, truncated to ``top_n``.
    """
    if not docs:
        return []

    top_n = Settings.RERANK_TOP_N if top_n is None else top_n
    top_n = min(top_n, len(docs))

    co = cohere.ClientV2(api_key=Settings.COHERE_API_KEY)
    response = co.rerank(
        model="rerank-multilingual-v3.0",
        query=query,
        documents=[doc.page_content for doc in docs],
        top_n=top_n,
    )
    return [docs[result.index] for result in response.results]
