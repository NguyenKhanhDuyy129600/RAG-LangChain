from dataclasses import dataclass
from typing import Literal


@dataclass
class NormalizedDocument:
    text: str
    source: str
    page: int
    parser: Literal["pymupdf4llm", "docling", "ocr", "llamaparse"]
    document_type: str | None = None


class FieldRegion:
    label_text: str
    label_start: int
    label_end: int
    value_start: int
    value_end: int
