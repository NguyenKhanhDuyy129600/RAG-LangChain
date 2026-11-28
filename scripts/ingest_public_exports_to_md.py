"""Ingest PDF trong data/public/exports → markdown + document bundle.

Public marketing: bỏ qua cổng PII (hotline/tên bác sĩ công khai).
Output: data/processed/<stem>.md (byproduct) +
    data/processed/bundles/<stem>.bundle.json (source of truth cho route/chunk).
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

import pymupdf
from docling.document_converter import DocumentConverter
from datetime import date
from ingestion.quality import IngestMetadata
from ingestion.common import (
    cal_md,
    gate_markdown,
    has_tables,
    write_md_file,
)
from ingestion.bundle import PageModel, bundle_path, new_bundle, save_bundle
from ingestion.dispatcher_pdf import (
    classify_page,
    docling_to_markdown,
    pymupdf4llm_to_document,
)

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "data" / "public" / "exports"


def parse_page(path: Path, page_num: int, converter: DocumentConverter) -> tuple[str, str, str] | None:
    """Trả (text, tier, speices) hoặc None nếu không parse được. Không chạy PII."""
    with pymupdf.open(path) as doc:
        species = classify_page(doc[page_num])

    if species in {"broken", "form"}:
        print(f"  page-{page_num} SKIP species={species}")
        return None

    if species == "scan":
        # Public exports hiện digital; scan vẫn thử Docling OCR path qua docling
        document = docling_to_markdown(path, page_num, converter)
        if gate_markdown(document.text):
            return document.text, "T2-scan", species
        return None

    # digital — cùng cascade dispatcher_pdf.dispatch_digital (không PII)
    if has_tables(path, page_num):
        document = docling_to_markdown(
            path, page_num, converter, stitch=True
        )
        if gate_markdown(document.text):
            return document.text, "T2-docling-table", species
        print(f"  page-{page_num} SKIP gate after docling table")
        return None

    document = pymupdf4llm_to_document(path, page_num)
    if gate_markdown(document.text):
        return document.text, "T1-pymupdf4llm", species

    document = docling_to_markdown(path, page_num, converter)
    if gate_markdown(document.text):
        return document.text, "T2-docling-fallback", species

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
        text, tier, speices = parsed
        ingest_meta = IngestMetadata(
            source=path.name,
            unit=f"page-{page_num}",
            tier=tier,
            species=speices,
            section="body",
            ingest_date=date.today(),
            pii_ok=True,       # public: skip PII
            mapping_key=None,
        )
        metadata = ingest_meta.model_dump(mode="json")
        metadata["page"] = page_num
        metadata["visibility"] = "public"

        # print(f"  page-{page_num} PASS tier={tier} chars={len(text)}")
        contents.append(f"<!-- page-{page_num} -->\n\n{text}")
        pages.append(
            {
                "text": text,
                "metadata": metadata
            }
        )

    md_path = cal_md(path)

    if contents:
        md_text = "\n\n---\n\n".join(contents)
        write_md_file(md_path, md_text)
        bundle = new_bundle(
            doc_id=path.stem,
            md_text=md_text,
            pages=[
                PageModel(
                    page=int(p["metadata"].get("page", i)),
                    text=p["text"],
                    metadata=p["metadata"],
                )
                for i, p in enumerate(pages)
            ],
            source_file=path.name,
        )
        save_bundle(bundle)
        print(f"  → {md_path}")
        print(f"  → {bundle_path(path.stem)}")
    else:
        if md_path.exists():
            md_path.unlink()
        stale_bundle = bundle_path(path.stem)
        if stale_bundle.exists():
            stale_bundle.unlink()
        print("  → không có trang PASS")


def main() -> None:
    converter = DocumentConverter()
    pdfs = sorted(EXPORTS.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"Không có PDF trong {EXPORTS}")
    for pdf in pdfs:
        ingest_pdf(pdf, converter)
    print("\nXong. Markdown: data/processed/<stem>.md")
    print("Bundles: data/processed/bundles/<stem>.bundle.json")


if __name__ == "__main__":
    main()
