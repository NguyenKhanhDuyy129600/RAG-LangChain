"""Build embedding index for the services table -> Chroma 'service_catalog'.

Run once (or whenever the catalog names/descriptions change):
    python scripts/build_service_index.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DB_PATH = ROOT / "data" / "public" / "sql" / "clinic.db"
COLLECTION = "service_catalog"


def load_services() -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT service_id, service_name, category, unit, description FROM services"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def embed_text(s: dict) -> str:
    return f"{s['service_name']} — {s['category']} — {s['description']}"


def build_index() -> None:
    from langchain_core.documents import Document
    from pipeline.retriever import load_store

    services = load_services()
    docs = [
        Document(
            page_content=embed_text(s),
            metadata={
                "service_id": s["service_id"],
                "service_name": s["service_name"],
                "category": s["category"],
                "unit": s["unit"],
                "description": s["description"],
            },
        )
        for s in services
    ]

    store = load_store(COLLECTION)
    store.reset_collection()  # drop any old index, then create an empty collection
    store.add_documents(docs)
    print(f"Indexed {len(docs)} services into '{COLLECTION}'")


if __name__ == "__main__":
    build_index()
