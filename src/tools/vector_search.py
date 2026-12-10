"""Hybrid retrieval pipeline: fusion queries -> BM25/vector -> RRF -> rerank."""

from langchain_core.documents import Document

from pipeline.generator import RagAnswer, ask
from pipeline.reranker import reranker
from pipeline.retriever import (
    bm25_search,
    generate_fusion_queries,
    get_all_documents,
    get_retriever,
    load_store,
    rrf_fuse,
    search,
)
from tools.types import Status, VectoreSearchResponse


def vector_search(question: str, list_store: list[str]) -> VectoreSearchResponse:
    """Search the clinic knowledge base for information such as services,
    prices, policies, and procedures, and return the most relevant chunks
    with citations. This is the default tool for general questions.

    Args:
        question: The customer question or topic to look up.
        list_store: Chroma collection names to search. Bound by the
            system from the caller's permission card — never filled by
            the LLM.

    Returns:
        A ``VectoreSearchResponse`` containing the reranked chunks and a
        success/not-found status.
    """
    list_chunks = []
    bm25 = []
    vector = []
    fusion_qrs = generate_fusion_queries(question)
    for store_name in list_store:
        store = load_store(store_name)
        vector_retriever = get_retriever(store)
        all_docs = get_all_documents(store)
        for qr in fusion_qrs:
            list_bm25 = bm25_search(all_docs, qr)
            list_vector = search(vector_retriever, qr)
            bm25.extend(list_bm25)
            vector.extend(list_vector)
    hybrid_result = rrf_fuse(bm25, vector)
    hybrid_search = reranker(hybrid_result, question)
    for chunk in hybrid_search:
        list_chunks.append(Document(page_content=chunk.page_content, metadata=chunk.metadata))
    if not list_chunks:
        return VectoreSearchResponse(
            list_chunks=list_chunks,
            list_store=list_store,
            status=Status.NOT_FOUND,
        )
    return VectoreSearchResponse(
        list_chunks=list_chunks,
        list_store=list_store,
        status=Status.SUCCESS,
    )


if __name__ == "__main__":
    result = vector_search("What is the capital of France?", ["user_store", "receptionist_store"])
    print(result)
