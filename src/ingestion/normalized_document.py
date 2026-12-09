"""Normalized document model shared across ingestion stages."""

from dataclasses import dataclass
from typing import Literal


@dataclass
class NormalizedDocument:
    """A parsed document page normalized to text plus provenance."""

    text: str
    source: str
    page: int
    parser: Literal["pymupdf4llm", "docling", "ocr", "llamaparse"]
    document_type: str | None = None


class FieldRegion:
    """Character offsets for a labeled field region in text."""

    label_text: str
    label_start: int
    label_end: int
    value_start: int
    value_end: int
