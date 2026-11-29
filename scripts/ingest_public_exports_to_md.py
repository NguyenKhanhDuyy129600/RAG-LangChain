"""Ingest PDF trong data/public/exports → markdown + document bundle.

Public marketing: build_ledger(public=True) — bỏ qua toàn bộ PII pipeline.
Output: data/processed/<stem>.md (byproduct) +
    data/processed/bundles/<stem>.bundle.json (source of truth cho route/chunk)
    + data/reports/<stem>_ledger.md.
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

from docling.document_converter import DocumentConverter

from ingestion.dispatcher_pdf import build_ledger
from ingestion.bundle import bundle_path

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "data" / "public" / "exports"


def main() -> None:
    converter = DocumentConverter()
    pdfs = sorted(EXPORTS.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"Không có PDF trong {EXPORTS}")
    for pdf in pdfs:
        print(f"\nĐang xử lý: {pdf.name}")
        rows = build_ledger(pdf, converter, public=True)
        passed = sum(1 for r in rows if r["status"] == "PASS")
        print(f"  → PASS={passed}/{len(rows)} pages")
        print(f"  → bundle: {bundle_path(pdf.stem)}")
    print("\nXong. Markdown: data/processed/<stem>.md")
    print("Bundles: data/processed/bundles/<stem>.bundle.json")


if __name__ == "__main__":
    main()
