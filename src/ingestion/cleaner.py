"""Text cleaning helpers for PDF/HTML ingestion."""

from collections import Counter
from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup
from markdownify import markdownify as md


def drop_repeated_lines(path: Path, min_pages: int) -> list[list[str]]:
    """Remove lines that appear on at least ``min_pages`` pages.

    Used to filter repeated PDF headers/footers before further processing.

    Args:
        path: PDF file to scan.
        min_pages: Minimum page count for a line to be considered boilerplate.

    Returns:
        Per-page lists of kept lines.
    """
    counts = Counter()
    with pymupdf.open(path) as pages:
        for page in pages:
            page_lines = page.get_text().splitlines()
            unique_lines = set()

            for line in page_lines:
                unique_lines.add(line)
            for line in unique_lines:
                counts[line] += 1

        bad_lines = set()
        for line, count in counts.items():
            if count >= min_pages:
                bad_lines.add(line)

        clean_lines = []
        for page in pages:
            page_lines = page.get_text().splitlines()
            kept_lines = []
            for line in page_lines:
                if line not in bad_lines:
                    kept_lines.append(line)
            clean_lines.append(kept_lines)
    print(f"BADLINES: {bad_lines}")
    print("==================")
    return clean_lines


def html_to_clean_markdown(html: str) -> str:
    """Convert HTML to markdown after removing boilerplate tags."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["nav", "footer", "script", "style"]):
        tag.decompose()

    cleaned = md(str(soup))
    return cleaned


def clean_html_file(path: Path) -> str:
    """Read an HTML file and return cleaned markdown."""
    html = path.read_text(encoding="utf-8")
    return html_to_clean_markdown(html)


def fix_broken_md_headings(file_content: str) -> str:
    """Normalize markdown headings that are missing a space after ``#``."""
    lines = file_content.splitlines()
    line_text = []
    docs = ""
    for line in lines:
        hashes = ""
        for char in line:
            if char == "#":
                hashes += char
            else:
                break
        title = line[len(hashes):].strip()
        if hashes == "":
            line_text.append(title)
        else:
            line_text.append(f"{hashes} {title}")

    return "\n".join(line_text)


if __name__ == "__main__":
    path = Path("data/raw/A6/clinic_doc_heading_gay.md")
    print(fix_broken_md_headings(path.read_text()))
