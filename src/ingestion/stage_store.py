"""Storage for chunk-stage outputs: parents in SQLite, children as JSON."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from langchain_core.documents import Document

PARENT_DB = Path("data/processed/parent_docs.db")
CHUNKS_DIR = Path("data/processed/chunks")


def _connect(db_path: Path = PARENT_DB) -> sqlite3.Connection:
    """Open the parent-docs SQLite database and ensure the schema exists."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS parent_docs (
            parent_id TEXT PRIMARY KEY,
            doc_id    TEXT NOT NULL,
            content   TEXT NOT NULL,
            metadata  TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_parent_docs_doc ON parent_docs(doc_id)")
    return conn


def save_parents(
    doc_id: str,
    parents: list[Document],
    db_path: Path = PARENT_DB,
) -> int:
    """Replace all parents for ``doc_id`` and return the inserted count."""
    conn = _connect(db_path)
    try:
        conn.execute("DELETE FROM parent_docs WHERE doc_id = ?", (doc_id,))
        conn.executemany(
            "INSERT INTO parent_docs (parent_id, doc_id, content, metadata) VALUES (?, ?, ?, ?)",
            [
                (
                    p.metadata["parent_id"],
                    doc_id,
                    p.page_content,
                    json.dumps(p.metadata, ensure_ascii=False),
                )
                for p in parents
            ],
        )
        conn.commit()
        return len(parents)
    finally:
        conn.close()


def delete_parents(doc_id: str, db_path: Path = PARENT_DB) -> int:
    """Delete all parents for ``doc_id`` and return the number removed."""
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            "DELETE FROM parent_docs WHERE doc_id = ?", (doc_id,)
        )
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def get_parent(parent_id: str, db_path: Path = PARENT_DB) -> Document | None:
    """Look up a parent document by ``parent_id`` for retrieval expansion."""
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT content, metadata FROM parent_docs WHERE parent_id = ?",
            (parent_id,),
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        return None
    return Document(
        page_content=row[0],
        metadata=json.loads(row[1]),
    )


def chunks_path(doc_id: str, chunks_dir: Path = CHUNKS_DIR) -> Path:
    """Return the JSON artifact path for a document's children."""
    return chunks_dir / f"{doc_id}.chunks.json"


def save_children(
    doc_id: str,
    children: list[Document],
    chunks_dir: Path = CHUNKS_DIR,
) -> Path:
    """Write children to JSON so the embed stage does not need to re-chunk."""
    out = chunks_path(doc_id, chunks_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        {"page_content": c.page_content, "metadata": c.metadata}
        for c in children
    ]
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    tmp.replace(out)
    return out


def load_children(
    doc_id: str,
    chunks_dir: Path = CHUNKS_DIR,
) -> list[Document]:
    """Load children documents for ``doc_id`` from the JSON artifact."""
    raw = json.loads(chunks_path(doc_id, chunks_dir).read_text(encoding="utf-8"))
    return [
        Document(page_content=item["page_content"], metadata=item["metadata"])
        for item in raw
    ]
