"""Map evidence assessments to PII actions (tokenize / keep / review)."""

from enum import Enum

from pydantic import BaseModel

from ingestion.pii.evidence import EvidenceAssessment, EvidenceStatus


class PIIAction(str, Enum):
    TOKENIZE = "TOKENIZE"
    KEEP = "KEEP"
    REVIEW = "REVIEW"

ROLE_POLICY_ACTION: dict[str, PIIAction] = {
    "CONTACT_PHONE": PIIAction.TOKENIZE,
    "CONTACT_EMAIL": PIIAction.TOKENIZE,
    "CUSTOMER_NAME": PIIAction.TOKENIZE,
    "BOOKING_REFERENCE": PIIAction.KEEP,
}

class PIIDecisionResult(BaseModel):
    candidate_start: int
    candidate_end: int
    role: str | None
    evidence_status: EvidenceStatus
    action: PIIAction
    reason: str

def policy_decision(evidence_assessment: EvidenceAssessment) -> PIIDecisionResult:
    """Resolve an EvidenceAssessment into a concrete PII action."""
    status = evidence_assessment.status
    candidate = evidence_assessment.evidence.candidate
    role = evidence_assessment.resolved_role
    
    if (
        status == EvidenceStatus.SUPPORTED
        and role is not None
        and role in ROLE_POLICY_ACTION
    ):
        return PIIDecisionResult(
            candidate_start = candidate.start,
            candidate_end = candidate.end,
            role = role,
            evidence_status = status,
            action = ROLE_POLICY_ACTION[role],
            reason = "SUPPORTED"
        )
    if (
        status == EvidenceStatus.CONTRADICTED
        and role is not None
        and ROLE_POLICY_ACTION.get(role) == PIIAction.KEEP
        ):
        return PIIDecisionResult(
            candidate_start = candidate.start,
            candidate_end = candidate.end,
            role = role,
            evidence_status = status,
            action = PIIAction.KEEP,
            reason = "CONTRADICTED_SAFE_ROLE",
        )
    else: 
        return PIIDecisionResult(
            candidate_start = candidate.start,
            candidate_end = candidate.end,
            role=role,
            evidence_status = status,
            action = PIIAction.REVIEW,
            reason = "NEED_REVIEW"
        )
        
