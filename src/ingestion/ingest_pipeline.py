"""Orchestrator stage chunk: bundle → parents (SQLite) + children (JSON).

Chạy độc lập với parse/route/embed — đọc bundle đã có sẵn.
Embed stage (sau) đọc data/processed/chunks/<doc_id>.chunks.json → vector store.
"""

from __future__ import annotations

from pathlib import Path

from ingestion.bundle import BUNDLE_DIR, iter_bundles, load_bundle
from ingestion.chunker import chunk_bundle
from ingestion.stage_store import save_children, save_parents


def ingest_bundles(
    bundle_dir: Path = BUNDLE_DIR,
    *,
    only_doc_ids: set[str] | None = None,
) -> list[dict]:
    """Chunk mọi bundle → parents vào parent_docs.db, children vào chunks/*.json.

    Trả summary per doc: {doc_id, parents, children, skipped_review}.
    """
    summaries: list[dict] = []
    for bpath in iter_bundles(bundle_dir):
        bundle = load_bundle(bpath)
        if only_doc_ids is not None and bundle.doc_id not in only_doc_ids:
            continue

        parents, children, _store = chunk_bundle(bpath)
        n_parents = save_parents(bundle.doc_id, parents)
        save_children(bundle.doc_id, children)

        n_review = sum(
            1 for b in (bundle.blocks or []) if b.type == "review"
        )
        summaries.append(
            {
                "doc_id": bundle.doc_id,
                "parents": n_parents,
                "children": len(children),
                "review_blocks": n_review,
            }
        )
        print(
            f"{bundle.doc_id}: parents={n_parents} children={len(children)} "
            f"review={n_review}"
        )
    return summaries


if __name__ == "__main__":
    ingest_bundles()
