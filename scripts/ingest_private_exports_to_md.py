"""Ingest PDF trong data/private/exports → markdown + bundle → route → chunk → embed.

Tài liệu nội bộ (không PII): build_ledger(internal=True) — skip PII analyzer,
visibility="private" → embed vào collection receptionist_store.
Output: data/processed/<stem>.md + bundles/ + chunks/ (doc_id = stem).
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

from docling.document_converter import DocumentConverter

from ingestion.dispatcher_pdf import build_ledger
from ingestion.bundle import bundle_path, source_status
from ingestion.common import cal_md
from ingestion.embed_store import embed_doc
from ingestion.ingest_pipeline import ingest_bundles
from ingestion.table_route_exec import route_document

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "data" / "private" / "exports"


def main() -> None:
    converter = DocumentConverter()
    pdfs = sorted(EXPORTS.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"Không có PDF trong {EXPORTS}")
    skipped = 0
    for pdf in pdfs:
        status = source_status(pdf)
        if status == "same":
            skipped += 1
            print(f"\n{pdf.name}: SKIP (source không đổi)")
            continue
        print(f"\nĐang xử lý: {pdf.name} [{status}]")
        rows = build_ledger(pdf, converter, internal=True)
        passed = sum(1 for r in rows if r["status"] == "PASS")
        print(f"  → PASS={passed}/{len(rows)} pages")
        print(f"  → bundle: {bundle_path(pdf.stem)}")

        # Cascade tiếp cho doc mới/đổi: route → chunk → embed
        route_document(cal_md(pdf), write=False)
        ingest_bundles(only_doc_ids={pdf.stem})
        embed_doc(pdf.stem)
        print(f"  → routed + chunked + embedded {pdf.stem}")
    print(f"\nXong. Skip {skipped}/{len(pdfs)} file không đổi.")


if __name__ == "__main__":
    main()
