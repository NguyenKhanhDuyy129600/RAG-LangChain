"""Document bundle: intermediate artifact between parse -> route -> chunk.

One file per source: ``data/processed/bundles/<doc_id>.bundle.json``.

- Parse stage writes: ``doc_id``, ``md_sha256``, ``source_sha256``, ``pages[]``.
- Route stage appends: ``blocks[]`` (with precomputed ``pages[]`` so chunking
  does not need to map offsets back).
- Chunk stage only reads.

See ``BUNDLE_PIPELINE.md`` at the repository root.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

BUNDLE_DIR = Path("data/processed/bundles")

BlockType = Literal["narrative", "sql_catalog", "review"]


class PageModel(BaseModel):
    """A parsed page: text plus metadata (tier/species/...)."""

    page: int
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class BlockModel(BaseModel):
    """A routed block with precomputed page mapping.

    ``source_markdown`` stores the original table markdown for ``review``
    blocks so reviewers can inspect the real table; ``block.text`` only holds
    a placeholder in that case.
    """

    type: BlockType
    text_replaced: str
    sql_table: str | None = None
    reason: str | None = None
    # start/end are offsets LOCAL to pages[page].text for per-page routing.
    start: int = 0
    end: int = 0
    page: int | None = None  # page_num in bundle.pages; None = whole-md fallback
    source_markdown: str | None = None


class Bundle(BaseModel):
    """Full document state across ingestion stages.

    ``overrides`` holds manual review decisions. Per-page route keys look like
    ``"{page}:{start}"`` where ``start`` is a local offset in page text. Legacy
    whole-file route keys are plain ``str(start)`` offsets in the joined
    markdown. Route-stage overrides apply before ``route_table`` so they are
    deterministic and cannot be overwritten by re-routing.
    """

    version: int = 1
    doc_id: str
    source_file: str = ""
    source_sha256: str = ""
    md_sha256: str = ""
    created_by: dict[str, str | None] = Field(
        default_factory=lambda: {"parse": None, "route": None}
    )
    pages: list[PageModel] = Field(default_factory=list)
    blocks: list[BlockModel] | None = None
    overrides: dict[str, dict[str, Any]] = Field(default_factory=dict)


def new_bundle(
    doc_id: str,
    md_text: str,
    pages: list[PageModel],
    *,
    source_file: str = "",
    source_path: Path | None = None,
) -> Bundle:
    """Create a bundle after the parse stage: pages present, blocks empty.

    Args:
        doc_id: Document identifier (usually the source file stem).
        md_text: Joined markdown text used for ``md_sha256``.
        pages: Parsed page models.
        source_file: Display name of the source file.
        source_path: Real source file path used for byte-level hashing.
    """
    return Bundle(
        doc_id=doc_id,
        source_file=source_file,
        source_sha256=source_sha256(source_path) if source_path else "",
        md_sha256=md_sha256(md_text),
        created_by={"parse": now_iso(), "route": None},
        pages=pages,
        blocks=None,
    )


def now_iso() -> str:
    """Return the current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def md_sha256(md_text: str) -> str:
    """Hash joined markdown to detect stale bundles after markdown changes."""
    return hashlib.sha256(md_text.encode("utf-8")).hexdigest()


def source_sha256(pdf_path: Path) -> str:
    """Hash source file bytes to detect input changes before parsing."""
    return hashlib.sha256(pdf_path.read_bytes()).hexdigest()


def bundle_path(doc_id: str, bundle_dir: Path = BUNDLE_DIR) -> Path:
    """Return the bundle JSON path for ``doc_id``."""
    return bundle_dir / f"{doc_id}.bundle.json"


def save_bundle(bundle: Bundle, path: Path | None = None) -> Path:
    """Write a bundle atomically via ``.tmp`` -> rename to avoid partial files."""
    out = path or bundle_path(bundle.doc_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(
        json.dumps(bundle.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    tmp.replace(out)
    return out


def load_bundle(path: Path) -> Bundle:
    """Load and validate a bundle JSON file."""
    return Bundle.model_validate_json(path.read_text(encoding="utf-8"))


def iter_bundles(bundle_dir: Path = BUNDLE_DIR) -> list[Path]:
    """Return sorted paths of all bundle JSON files in ``bundle_dir``."""
    return sorted(bundle_dir.glob("*.bundle.json"))


def source_status(file_path: Path) -> Literal["new", "changed", "same"]:
    """Classify a source file as new/changed/same by comparing source hashes."""
    doc_id = file_path.stem
    bundle_file = bundle_path(doc_id)
    if not bundle_file.exists():
        return "new"
    bundle = load_bundle(bundle_file)
    if not bundle.source_sha256 or bundle.source_sha256 != source_sha256(file_path):
        return "changed"
    return "same"


def collect_review_items(bundle_dir: Path = BUNDLE_DIR) -> list[dict[str, Any]]:
    """Collect all ``review`` blocks across bundles (replaces review_queue.json).

    Each item contains ``doc_id``, ``block_index``, ``start``, ``end``,
    ``page``, ``reason``, and ``source_markdown``.
    """
    items: list[dict[str, Any]] = []
    for path in iter_bundles(bundle_dir):
        bundle = load_bundle(path)
        for bi, block in enumerate(bundle.blocks or []):
            if block.type != "review":
                continue
            items.append(
                {
                    "doc_id": bundle.doc_id,
                    "source_file": bundle.source_file,
                    "block_index": bi,
                    "start": block.start,
                    "end": block.end,
                    "page": block.page,
                    "reason": block.reason,
                    "source_markdown": block.source_markdown,
                }
            )
    return items
