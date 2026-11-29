"""Embed stage: chunks/*.json → Chroma.

Doc-level idempotent: delete(where doc_id) trước, add_documents sau.
child_id deterministic → vector id = metadata.child_id.
Parents KHÔNG embed — nằm trong parent_docs.db, retrieve expand sau.
"""

from __future__ import annotations

from pathlib import Path

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings

from ingestion.config import Settings
from ingestion.stage_store import CHUNKS_DIR, load_children


def get_store() -> Chroma:
    """Chroma store chung (collection mặc định 'langchain' — retriever đang dùng)."""
    embedding = OllamaEmbeddings(
        base_url=Settings.OLLAMA_BASE_URL,
        model=Settings.EMBEDDINGS_MODEL,
    )
    return Chroma(
        embedding_function=embedding,
        persist_directory=Settings.CHROMA_PERSIST_DIR,
    )


def _with_ids(children: list[Document]) -> list[Document]:
    """Gán vector id = child_id deterministic (doc::b::p::child)."""
    for c in children:
        c.id = c.metadata.get("child_id")
    return children


def embed_doc(store: Chroma, doc_id: str) -> int:
    """Re-embed 1 doc: xóa mọi vector của doc_id trong Chroma rồi upsert mới.

    Trả số children đã embed. Doc không có chunks → chỉ delete, return 0.
    """
    children = load_children(doc_id, CHUNKS_DIR)
    store.delete(where={"doc_id": doc_id})
    if children:
        store.add_documents(_with_ids(children))
    return len(children)


def embed_all(
    store: Chroma,
    chunks_dir: Path = CHUNKS_DIR,
    *,
    only_doc_ids: set[str] | None = None,
) -> dict[str, int]:
    """Embed mọi doc có chunks/*.json. Trả {doc_id: n_children}."""
    results: dict[str, int] = {}
    for cpath in sorted(chunks_dir.glob("*.chunks.json")):
        doc_id = cpath.name[: -len(".chunks.json")]
        if only_doc_ids is not None and doc_id not in only_doc_ids:
            continue
        results[doc_id] = embed_doc(store, doc_id)
        print(f"{doc_id}: embedded {results[doc_id]} children")
    return results


def delete_doc_vectors(store: Chroma, doc_id: str) -> None:
    """Xóa mọi vector của doc khỏi Chroma (không đụng artifacts local)."""
    store.delete(where={"doc_id": doc_id})


def reset_collection(persist_dir: str | Path = Settings.CHROMA_PERSIST_DIR) -> None:
    """Xóa TOÀN BỘ collection trong Chroma persist dir (dùng khi đổi schema)."""
    client = chromadb.PersistentClient(path=str(persist_dir))
    for col in client.list_collections():
        client.delete_collection(col.name)
        print(f"deleted collection: {col.name}")


if __name__ == "__main__":
    store = get_store()
    embed_all(store)
