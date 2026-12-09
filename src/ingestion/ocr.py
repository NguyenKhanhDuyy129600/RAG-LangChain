"""OCR helpers for scanned PDF pages."""

import unicodedata
from pathlib import Path

from jiwer import cer

from ingestion.normalized_document import NormalizedDocument


def to_nfc(content: str) -> str:
    """Normalize text to Unicode NFC."""
    return unicodedata.normalize("NFC", content)


def ocr_scan(path: Path, page_num: int, converter) -> NormalizedDocument:
    """Convert a single scanned page to normalized markdown via ``converter``."""
    path = Path(path)

    result = converter.convert(
        path,
        page_range=(page_num + 1, page_num + 1)
    )
    markdown = result.document.export_to_markdown()
    normalized_text = to_nfc(markdown)
    return NormalizedDocument(
        normalized_text, str(path), page_num, "ocr"
    )


def cer_against_gold(ref, hyp) -> float:
    """Return character error rate percentage between reference and hypothesis."""
    return (cer(ref, hyp) * 100)
