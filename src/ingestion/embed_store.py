"""Embed stage: chunks/*.json -> Chroma (two physical collections).

- ``user_store``         <- chunks with ``metadata.visibility == "public"``
- ``receptionist_store`` <- chunks with ``visibility == "private"``

Embedding is document-level idempotent: delete by ``doc_id`` in both
collections before adding documents to the collection matching visibility.
When a document changes visibility, its vectors move stores on the next embed.
``child_id`` is deterministic, so the vector id equals ``metadata.child_id``.
Parents are not embedded; they live in ``parent_docs.db`` for retrieval-time
context expansion.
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
    """Return a cached Chroma store for ``collection_name``."""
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
    """Assign deterministic vector ids from ``child_id`` metadata."""
    for c in children:
        c.id = c.metadata.get("child_id")
    return children


def _target_collection(children: list[Document]) -> str:
    """Return the collection name for a document's visibility.

    Defaults to the private collection when visibility metadata is missing.
    """
    for c in children:
        vis = c.metadata.get("visibility")
        if vis:
            return PUBLIC_COLLECTION if vis == "public" else PRIVATE_COLLECTION
    return PRIVATE_COLLECTION


def embed_doc(doc_id: str) -> int:
    """Re-embed one document into the collection matching its visibility.

    Returns:
        Number of child chunks embedded.
    """
    children = load_children(doc_id, CHUNKS_DIR)
    # Delete doc_id from both collections so stale vectors cannot survive a
    # visibility change.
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
    """Embed every document with a ``*.chunks.json`` artifact.

    Returns:
        Mapping of ``doc_id`` to the number of embedded children.
    """
    results: dict[str, int] = {}
    for cpath in sorted(chunks_dir.glob("*.chunks.json")):
        doc_id = cpath.name[: -len(".chunks.json")]
        if only_doc_ids is not None and doc_id not in only_doc_ids:
            continue
        results[doc_id] = embed_doc(doc_id)
        print(f"{doc_id}: embedded {results[doc_id]} children")
    return results


def delete_doc_vectors(doc_id: str) -> None:
    """Delete all vectors for ``doc_id`` from both collections."""
    for name in _COLLECTIONS:
        get_store(name).delete(where={"doc_id": doc_id})


def reset_collection(persist_dir: str | Path = Settings.CHROMA_PERSIST_DIR) -> None:
    """Delete every collection in the Chroma persist directory."""
    client = chromadb.PersistentClient(path=str(persist_dir))
    for col in client.list_collections():
        client.delete_collection(col.name)
        print(f"deleted collection: {col.name}")


if __name__ == "__main__":
    embed_all()
