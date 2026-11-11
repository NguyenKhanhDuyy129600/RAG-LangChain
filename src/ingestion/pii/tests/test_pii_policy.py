from presidio_analyzer import RecognizerResult

from ingestion.pii.candidate_evidence import CandidateBatchEvidence
from ingestion.pii.context.context_evidence import (
    ContextEvidence,
    ContextProvider,
    ContextStatus,
)
from ingestion.pii.evidence_assessment import (
    EvidenceAssessment,
    EvidenceStatus,
)
from ingestion.pii.pii_policy import PIIAction, policy_decision
from ingestion.pii.pii_validator import (
    PhoneDetail,
    ValidateCandidateResult,
    ValidateStatus,
)


def _assessment(
    *,
    status: EvidenceStatus,
    resolved_role: str | None,
) -> EvidenceAssessment:
    return EvidenceAssessment(
        evidence=CandidateBatchEvidence(
            candidate=RecognizerResult(
                entity_type="PHONE_NUMBER",
                start=20,
                end=30,
                score=0.85,
            ),
            validation=ValidateCandidateResult(
                status=ValidateStatus.VALID,
                normalized="+84901234567",
                detail=PhoneDetail(
                    is_possible=True,
                    is_valid=True,
                    number_type="MOBILE",
                ),
                reason=None,
            ),
            context=ContextEvidence(
                candidate_start=20,
                candidate_end=30,
                provider=ContextProvider.FIELD_ALIAS,
                status=ContextStatus.MATCHED,
                role=resolved_role,
            ),
        ),
        status=status,
        resolved_role=resolved_role,
        reasons=("TEST",),
    )


def test_supported_contact_phone_tokenizes():
    result = policy_decision(
        _assessment(
            status=EvidenceStatus.SUPPORTED,
            resolved_role="CONTACT_PHONE",
        )
    )
    assert result.action == PIIAction.TOKENIZE
    assert result.role == "CONTACT_PHONE"
    assert result.reason == "SUPPORTED"


def test_supported_booking_reference_keeps():
    result = policy_decision(
        _assessment(
            status=EvidenceStatus.SUPPORTED,
            resolved_role="BOOKING_REFERENCE",
        )
    )
    assert result.action == PIIAction.KEEP


def test_contradicted_safe_role_keeps():
    result = policy_decision(
        _assessment(
            status=EvidenceStatus.CONTRADICTED,
            resolved_role="BOOKING_REFERENCE",
        )
    )
    assert result.action == PIIAction.KEEP
    assert result.role == "BOOKING_REFERENCE"
    assert result.reason == "CONTRADICTED_SAFE_ROLE"


def test_supported_clinic_hotline_keeps():
    result = policy_decision(
        _assessment(
            status=EvidenceStatus.SUPPORTED,
            resolved_role="CLINIC_HOTLINE",
        )
    )
    assert result.action == PIIAction.KEEP
    assert result.role == "CLINIC_HOTLINE"
    assert result.reason == "SUPPORTED"


def test_supported_contact_email_tokenizes():
    result = policy_decision(
        _assessment(
            status=EvidenceStatus.SUPPORTED,
            resolved_role="CONTACT_EMAIL",
        )
    )
    assert result.action == PIIAction.TOKENIZE
    assert result.role == "CONTACT_EMAIL"
    assert result.reason == "SUPPORTED"


def test_missing_role_reviews():
    result = policy_decision(
        _assessment(
            status=EvidenceStatus.INSUFFICIENT,
            resolved_role=None,
        )
    )
    assert result.action == PIIAction.REVIEW
    assert result.role is None


def test_supported_unknown_role_reviews():
    result = policy_decision(
        _assessment(
            status=EvidenceStatus.SUPPORTED,
            resolved_role="UNKNOWN_ROLE",
        )
    )
    assert result.action == PIIAction.REVIEW
    assert result.reason == "NEED_REVIEW"
