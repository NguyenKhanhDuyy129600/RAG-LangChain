

from dataclasses import dataclass

from ingestion.normalized_document import NormalizedDocument


@dataclass
class PIIProcessingResult:
    document: NormalizedDocument | None #có sanitized text nếu được TOKEN
    has_pii: bool
    review_required: bool 
    mapping_key: str | None
    reason: str | None = None

