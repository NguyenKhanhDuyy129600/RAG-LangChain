"""Kho output của stage chunk — parents (SQLite lookup) + children (JSON artifact).

- parents: KHÔNG embed — chỉ lookup khi retrieve ra child cần context rộng.
- children: JSON per doc_id — embed stage sau đọc file này → vector store.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from langchain_core.documents import Document

PARENT_DB = Path("data/processed/parent_docs.db")
CHUNKS_DIR = Path("data/processed/chunks")


def _connect(db_path: Path = PARENT_DB) -> sqlite3.Connection:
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
    """Replace toàn bộ parents của doc_id (re-ingest an toàn, không duplicate)."""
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
    """Xóa toàn bộ parents của doc_id."""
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
    """Lookup parent theo parent_id — dùng lúc retrieval expand context."""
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
    return chunks_dir / f"{doc_id}.chunks.json"


def save_children(
    doc_id: str,
    children: list[Document],
    chunks_dir: Path = CHUNKS_DIR,
) -> Path:
    """Ghi children ra JSON — embed stage đọc lại, không cần re-chunk."""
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
    raw = json.loads(chunks_path(doc_id, chunks_dir).read_text(encoding="utf-8"))
    return [
        Document(page_content=item["page_content"], metadata=item["metadata"])
        for item in raw
    ]

