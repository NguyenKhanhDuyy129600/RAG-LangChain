from dataclasses import dataclass

from presidio_analyzer import RecognizerResult

from ingestion.pii.context.context_evidence import ContextEvidence
from ingestion.pii.pii_validator import ValidateCandidateResult

@dataclass(frozen=True)
class CandidateBatchEvidence:
    candidate: RecognizerResult
    validation: ValidateCandidateResult | None
    context: ContextEvidence