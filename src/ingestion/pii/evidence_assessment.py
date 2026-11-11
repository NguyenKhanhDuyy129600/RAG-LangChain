from dataclasses import dataclass
from enum import Enum

from ingestion.pii.candidate_evidence import CandidateBatchEvidence


class EvidenceStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    CONFLICT = "CONFLICT"
    INSUFFICIENT = "INSUFFICIENT"


@dataclass(frozen=True)
class EvidenceAssessment:
    evidence: CandidateBatchEvidence
    status: EvidenceStatus
    resolved_role: str | None
    reasons: tuple[str, ...]



