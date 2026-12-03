"""Embed stage: chunks/*.json → Chroma (2 collection vật lý).

- user_store        ← chunk có metadata.visibility = "public"
- receptionist_store ← chunk có visibility = "private" (internal + PII)

Doc-level idempotent: delete(where doc_id) ở CẢ 2 collection trước,
add_documents vào collection đúng visibility. Doc đổi visibility thì
vector tự "nhảy store" sau lần embed lại.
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

PUBLIC_COLLECTION = "user_store"
PRIVATE_COLLECTION = "receptionist_store"
_COLLECTIONS = (PUBLIC_COLLECTION, PRIVATE_COLLECTION)

_stores: dict[str, Chroma] = {}


def get_store(collection_name: str = PUBLIC_COLLECTION) -> Chroma:
    """Chroma store theo collection name (cache trong process)."""
    if collection_name not in _stores:
        embedding = OllamaEmbeddings(
            base_url=Settings.OLLAMA_BASE_URL,
            model=Settings.EMBEDDINGS_MODEL,
        )
        _stores[collection_name] = Chroma(
            collection_name=collection_name,
            embedding_function=embedding,
            persist_directory=Settings.CHROMA_PERSIST_DIR,
        )
    return _stores[collection_name]


def _with_ids(children: list[Document]) -> list[Document]:
    """Gán vector id = child_id deterministic (doc::b::p::child)."""
    for c in children:
        c.id = c.metadata.get("child_id")
    return children


def _target_collection(children: list[Document]) -> str:
    """visibility của doc → tên collection. Mặc định private nếu thiếu."""
    for c in children:
        vis = c.metadata.get("visibility")
        if vis:
            return PUBLIC_COLLECTION if vis == "public" else PRIVATE_COLLECTION
    return PRIVATE_COLLECTION


def embed_doc(doc_id: str) -> int:
    """Re-embed 1 doc vào collection theo visibility. Trả số children."""
    children = load_children(doc_id, CHUNKS_DIR)
    # Xóa doc_id ở cả 2 collection — tránh stale khi doc đổi visibility
    for name in _COLLECTIONS:
        get_store(name).delete(where={"doc_id": doc_id})
    if children:
        get_store(_target_collection(children)).add_documents(
            _with_ids(children)
        )
    return len(children)


def embed_all(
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
        results[doc_id] = embed_doc(doc_id)
        print(f"{doc_id}: embedded {results[doc_id]} children")
    return results


def delete_doc_vectors(doc_id: str) -> None:
    """Xóa mọi vector của doc ở cả 2 collection (không đụng artifacts local)."""
    for name in _COLLECTIONS:
        get_store(name).delete(where={"doc_id": doc_id})


def reset_collection(persist_dir: str | Path = Settings.CHROMA_PERSIST_DIR) -> None:
    """Xóa TOÀN BỘ collection trong Chroma persist dir (dùng khi đổi schema)."""
    client = chromadb.PersistentClient(path=str(persist_dir))
    for col in client.list_collections():
        client.delete_collection(col.name)
        print(f"deleted collection: {col.name}")


if __name__ == "__main__":
    embed_all()
