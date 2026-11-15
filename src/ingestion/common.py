from pathlib import Path

import pymupdf


def gate_markdown(md: str) -> bool:
    if not md.strip():
        return False
    if "<!-- Start of picture text -->" in md:
        return False
    return True


def cal_md(pdf_path: Path) -> Path:
    return Path("data/processed") / (Path(pdf_path).stem + ".md")


def cal_pages_json(pdf_path: Path) -> Path:
    """Page-level text + metadata — tách khỏi markdown đã ghép."""
    return Path("data/processed/pages") / (Path(pdf_path).stem + ".pages.json")


def write_md_file(path: Path, content: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")



def has_tables(file_path: Path, page_num: int) -> bool:
    with pymupdf.open(file_path) as doc:
        tab = doc[page_num].find_tables().tables
        return bool(tab)


def probe_pdf(path: Path) -> str:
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
