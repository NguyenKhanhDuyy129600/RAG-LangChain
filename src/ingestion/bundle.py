"""Document bundle: artifact trung gian giữa parse → route → chunk.

Một file per source: data/processed/bundles/<doc_id>.bundle.json
- Parse stage ghi: doc_id, md_sha256, source_sha256, pages[]
- Route stage append: blocks[] (kèm pages[] tính sẵn — chunk không phải map lại)
- Chunk stage chỉ đọc.

Xem BUNDLE_PIPELINE.md ở root repo.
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
    """Một trang đã parse: text + metadata (tier/species/...)."""

    page: int
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class BlockModel(BaseModel):
    """Một block sau route; pages[] tính sẵn tại route stage (option A).

    source_markdown: bảng gốc trong md — chỉ set cho block review
    (để người review đọc lại bảng thật, vì block.text chỉ là placeholder).
    """

    type: BlockType
    text_replaced: str
    sql_table: str | None = None
    reason: str | None = None
    # start/end = offset LOCAL trong pages[page].text (per-page route)
    start: int = 0
    end: int = 0
    page: int | None = None  # page_num trong bundle.pages; None = fallback whole-md
    source_markdown: str | None = None


class Bundle(BaseModel):
    """Toàn bộ trạng thái của một document qua các stage.

    overrides: quyết định tay của người review.
    Key per-page route: "{page}:{start}" (start = offset local trong page text).
    Legacy whole-file route: str(start) = offset trong md đã join.
    Route stage áp trước route_table → deterministic, không bị re-route ghi đè.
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
    """Bundle sau parse stage: pages có, blocks=null.

    source_path: đường dẫn file nguồn thật (PDF) để hash bytes.
    source_file chỉ là tên hiển thị — không đủ để hash.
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
    return datetime.now(timezone.utc).isoformat()


def md_sha256(md_text: str) -> str:
    """Hash của markdown đã join — phát hiện md đổi → bundle stale."""
    return hashlib.sha256(md_text.encode("utf-8")).hexdigest()


def source_sha256(pdf_path: Path) -> str:
    """Hash bytes file nguồn (PDF) — detect input đổi trước khi parse."""
    return hashlib.sha256(pdf_path.read_bytes()).hexdigest()


def bundle_path(doc_id: str, bundle_dir: Path = BUNDLE_DIR) -> Path:
    return bundle_dir / f"{doc_id}.bundle.json"


def save_bundle(bundle: Bundle, path: Path | None = None) -> Path:
    """Ghi bundle atomic: .tmp → rename, tránh file nửa vời khi crash."""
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
    return Bundle.model_validate_json(path.read_text(encoding="utf-8"))


def iter_bundles(bundle_dir: Path = BUNDLE_DIR) -> list[Path]:
    return sorted(bundle_dir.glob("*.bundle.json"))

def source_status(file_path: Path) -> Literal["new", "changed", "same"]:
    """file_path → doc_id=stem → check bundle tồn tại + source_sha256."""
    doc_id = file_path.stem
    bunlde_path = bundle_path(doc_id)
    if not bunlde_path.exists():
        return "new"
    bundle = load_bundle(bunlde_path)
    if not bundle.source_sha256 or bundle.source_sha256 != source_sha256(file_path):
        return "changed"
    return "same"

def collect_review_items(bundle_dir: Path = BUNDLE_DIR) -> list[dict[str, Any]]:
    """Quét mọi bundle → danh sách block type=review (thay review_queue.json).

    Mỗi item: doc_id, block_index, start, end, page, reason, source_markdown.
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
