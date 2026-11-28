"""Document bundle: artifact trung gian giữa parse → route → chunk.

Một file per source: data/processed/bundles/<doc_id>.bundle.json
- Parse stage ghi: doc_id, md_sha256, pages[]
- Route stage append: blocks[] (kèm pages[] tính sẵn — chunk không phải map lại)
- Chunk stage chỉ đọc.

Xem BUNDLE_PIPELINE.md ở root repo.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

BUNDLE_DIR = Path("data/processed/bundles")

_PAGE_MARKER = re.compile(r"<!--\s*page-(\d+)\s*-->")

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
    text: str
    sql_table: str | None = None
    reason: str | None = None
    start: int = 0
    end: int = 0
    pages: list[int] = Field(default_factory=list)
    source_markdown: str | None = None


class Bundle(BaseModel):
    """Toàn bộ trạng thái của một document qua các stage.

    overrides: quyết định tay của người review, key = str(start) của bảng
    trong md (offset stable miễn md không đổi). Route stage áp trước
    route_table → deterministic, không bị re-route ghi đè.
    """

    version: int = 1
    doc_id: str
    source_file: str = ""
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
) -> Bundle:
    """Bundle sau parse stage: pages có, blocks=null."""
    return Bundle(
        doc_id=doc_id,
        source_file=source_file,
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


def page_offsets(md_text: str) -> dict[int, int]:
    """Map page_num → char offset của marker `<!-- page-N -->` trong md.

    .md assemble: `<!-- page-N -->\\n\\n{text}` join bằng `\\n\\n---\\n\\n`.
    Dùng marker làm mốc — không phụ thuộc separator.
    """
    return {int(m.group(1)): m.start() for m in _PAGE_MARKER.finditer(md_text)}


def iter_bundles(bundle_dir: Path = BUNDLE_DIR) -> list[Path]:
    return sorted(bundle_dir.glob("*.bundle.json"))


def collect_review_items(bundle_dir: Path = BUNDLE_DIR) -> list[dict[str, Any]]:
    """Quét mọi bundle → danh sách block type=review (thay review_queue.json).

    Mỗi item: doc_id, block_index, start, end, pages, reason, source_markdown.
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
                    "pages": block.pages,
                    "reason": block.reason,
                    "source_markdown": block.source_markdown,
                }
            )
    return items


def block_pages(
    start: int,
    end: int,
    offsets: dict[int, int],
    md_len: int,
) -> list[int]:
    """Block [start, end) span qua những page nào.

    offsets: kết quả page_offsets(md_text) — page_num → offset marker.
    Vùng page i = [offset_i, offset_{i+1}); page cuối tới hết file (md_len).
    Block giao vùng nào → thuộc page đó. Thứ tự trả về = thứ tự xuất hiện.
    """
    ordered = sorted(offsets.items(), key=lambda kv: kv[1])  # [(page, offset), ...]
    pages: list[int] = []
    for i, (page_num, off) in enumerate(ordered):
        region_end = ordered[i + 1][1] if i + 1 < len(ordered) else md_len
        if start < region_end and end > off:
            pages.append(page_num)
    return pages
