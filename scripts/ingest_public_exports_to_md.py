"""Ingest PDF trong data/public/exports → markdown (dùng parser cascade của dispatcher).

Public marketing: bỏ qua cổng PII (hotline/tên bác sĩ công khai).
Output: data/processed/<stem>.md + data/processed/pages/<stem>.pages.json
    (cal_md / cal_pages_json trong ingestion.common).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

import pymupdf
from docling.document_converter import DocumentConverter

from ingestion.common import (
    cal_md,
    cal_pages_json,
    gate_markdown,
    has_tables,
    write_md_file,
)
from ingestion.dispatcher_pdf import (
    classify_page,
    docling_to_markdown,
    pymupdf4llm_to_document,
)

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "data" / "public" / "exports"


def parse_page(path: Path, page_num: int, converter: DocumentConverter) -> tuple[str, str] | None:
    """Trả (text, tier) hoặc None nếu không parse được. Không chạy PII."""
    with pymupdf.open(path) as doc:
        species = classify_page(doc[page_num])

    if species in {"broken", "form"}:
        print(f"  page-{page_num} SKIP species={species}")
        return None

    if species == "scan":
        # Public exports hiện digital; scan vẫn thử Docling OCR path qua docling
        document = docling_to_markdown(path, page_num, converter)
        if gate_markdown(document.text):
            return document.text, "T2-scan"
        return None

    # digital — cùng cascade dispatcher_pdf.dispatch_digital (không PII)
    if has_tables(path, page_num):
        document = docling_to_markdown(
            path, page_num, converter, stitch=True
        )
        if gate_markdown(document.text):
            return document.text, "T2-docling-table"
        print(f"  page-{page_num} SKIP gate after docling table")
        return None

    document = pymupdf4llm_to_document(path, page_num)
    if gate_markdown(document.text):
        return document.text, "T1-pymupdf4llm"

    document = docling_to_markdown(path, page_num, converter)
    if gate_markdown(document.text):
        return document.text, "T2-docling-fallback"

    print(f"  page-{page_num} SKIP all tiers")
    return None


def ingest_pdf(path: Path, converter: DocumentConverter) -> None:
    print(f"\nĐang xử lý: {path.name}")
    contents: list[str] = []
    pages: list[dict] = []

    with pymupdf.open(path) as doc:
        total = doc.page_count

    for page_num in range(total):
        parsed = parse_page(path, page_num, converter)
        if not parsed:
            continue
        text, tier = parsed
        print(f"  page-{page_num} PASS tier={tier} chars={len(text)}")
        contents.append(f"<!-- page-{page_num} -->\n\n{text}")
        pages.append(
            {
                "text": text,
                "metadata": {
                    "source": path.name,
                    "page": page_num,
                    "tier": tier,
                    "visibility": "public",
                },
            }
        )

    md_path = cal_md(path)
    pages_path = cal_pages_json(path)

    if contents:
        write_md_file(md_path, "\n\n---\n\n".join(contents))
        pages_path.parent.mkdir(parents=True, exist_ok=True)
        pages_path.write_text(
            json.dumps(pages, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"  → {md_path}")
    else:
        if md_path.exists():
            md_path.unlink()
        if pages_path.exists():
            pages_path.unlink()
        print("  → không có trang PASS")


def main() -> None:
    converter = DocumentConverter()
    pdfs = sorted(EXPORTS.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"Không có PDF trong {EXPORTS}")
    for pdf in pdfs:
        ingest_pdf(pdf, converter)
    print("\nXong. Markdown: data/processed/<stem>.md")
    print("Pages JSON: data/processed/pages/<stem>.pages.json")


if __name__ == "__main__":
    main()
