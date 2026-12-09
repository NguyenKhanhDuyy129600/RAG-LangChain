"""Context evidence model: which field role a candidate likely belongs to."""

import re
from dataclasses import dataclass
from enum import Enum

class ContextStatus(str, Enum):
    MATCHED = "MATCHED"
    NOT_FOUND = "NOT_FOUND"
    AMBIGUOUS = "AMBIGUOUS"

class ContextProvider(str, Enum):
    FIELD_ALIAS = "FIELD_ALIAS"
    LINGUISTIC = "LINGUISTIC"
    DOCUMENT = "DOCUMENT"
    
@dataclass(frozen=True)
class ContextEvidence:
    candidate_start: int 
    candidate_end: int 
    provider: ContextProvider
    status: ContextStatus
    role: str | None = None
    label_text: str | None = None
    label_start: int | None = None
    label_end: int | None = None
    reason: str | None = None
