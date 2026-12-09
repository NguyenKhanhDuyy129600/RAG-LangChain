"""Shared helpers for ingestion paths, markdown gating, and PDF probing."""

from pathlib import Path

import pymupdf


def gate_markdown(md: str) -> bool:
    """Return True when markdown is non-empty and not picture-text boilerplate."""
    if not md.strip():
        return False
    if "<!-- Start of picture text -->" in md:
        return False
    return True


def cal_md(pdf_path: Path) -> Path:
    """Return the processed markdown path for a PDF."""
    return Path("data/processed") / (Path(pdf_path).stem + ".md")


def cal_pages_json(pdf_path: Path) -> Path:
    """Return the page-level JSON path for a PDF.

    This keeps per-page text and metadata separate from the joined markdown.
    """
    return Path("data/processed/pages") / (Path(pdf_path).stem + ".pages.json")


def write_md_file(path: Path, content: str) -> None:
    """Write markdown content to ``path``, creating parent directories."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def has_tables(file_path: Path, page_num: int) -> bool:
    """Return True when a PDF page contains detectable tables."""
    with pymupdf.open(file_path) as doc:
        tab = doc[page_num].find_tables().tables
        return bool(tab)


def probe_pdf(path: Path) -> str:
    """Classify a PDF as digital, form, scan, or broken."""
    try:
        with pymupdf.open(path) as doc:
            if doc.page_count == 0:
                return "broken"
            page = doc[0]
            if next(page.widgets() or iter(()), None) is not None:
                return "form"
            text = page.get_text().strip()
            if not text and page.get_images():
                return "scan"
            if not text:
                return "broken"
            return "digital"
    except pymupdf.FileDataError:
        return "broken"
