from dataclasses import dataclass
from typing import Literal

@dataclass
class NormalizedDocument:
    text: str
    source: str
    page: int
    parser: Literal["pymupdf4llm", "docling", "ocr"]
    document_type: str | None = None