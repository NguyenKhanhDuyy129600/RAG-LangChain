from presidio_analyzer import RecognizerResult

from ingestion.pii.candidate_evidence import CandidateBatchEvidence
from ingestion.pii.context.context_evidence import (
    ContextEvidence,
    ContextProvider,
    ContextStatus,
)
from ingestion.pii.evidence_aggregator import aggregate_candidate_evidence
from ingestion.pii.evidence_assessment import EvidenceStatus
from ingestion.pii.pii_validator import (
    EmailDetail,
    PhoneDetail,
    ValidateCandidateResult,
    ValidateStatus,
)


def _make_evidence(
    *,
    entity_type: str = "PHONE_NUMBER",
    validation: ValidateCandidateResult | None = None,
    status: ContextStatus = ContextStatus.MATCHED,
    role: str | None = "CONTACT_PHONE",
) -> CandidateBatchEvidence:
    return CandidateBatchEvidence(
        candidate=RecognizerResult(
            entity_type=entity_type,
            start=20,
            end=30,
            score=0.85,
        ),
        validation=validation,
        context=ContextEvidence(
            candidate_start=20,
            candidate_end=30,
            provider=ContextProvider.FIELD_ALIAS,
            status=status,
            role=role,
            label_start=0,
            label_end=19,
            reason=None,
        ),
    )


def _valid_phone() -> ValidateCandidateResult:
    return ValidateCandidateResult(
        status=ValidateStatus.VALID,
        normalized="+84901234567",
        detail=PhoneDetail(
            is_possible=True,
            is_valid=True,
            number_type="MOBILE",
        ),
        reason=None,
    )


def _invalid_phone() -> ValidateCandidateResult:
    return ValidateCandidateResult(
        status=ValidateStatus.INVALID,
        normalized=None,
        detail=PhoneDetail(
            is_possible=False,
            is_valid=False,
            number_type="UNKNOWN",
        ),
        reason=["PHONE_INVALID"],
    )


def _valid_email() -> ValidateCandidateResult:
    return ValidateCandidateResult(
        status=ValidateStatus.VALID,
        normalized="a@b.com",
        detail=EmailDetail(syntax_valid=True),
        reason=None,
    )


def test_supported_phone_on_contact_phone():
    evidence = _make_evidence(
        entity_type="PHONE_NUMBER",
        validation=_valid_phone(),
        role="CONTACT_PHONE",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.SUPPORTED
    assert assessment.resolved_role == "CONTACT_PHONE"
    assert assessment.reasons == ("ENTITY_VALIDATION_CONTEXT_AGREE",)


def test_supported_email_on_contact_email():
    evidence = _make_evidence(
        entity_type="EMAIL_ADDRESS",
        validation=_valid_email(),
        role="CONTACT_EMAIL",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.SUPPORTED
    assert assessment.resolved_role == "CONTACT_EMAIL"
    assert assessment.reasons == ("ENTITY_VALIDATION_CONTEXT_AGREE",)


def test_conflict_when_context_ambiguous():
    evidence = _make_evidence(
        validation=_valid_phone(),
        status=ContextStatus.AMBIGUOUS,
        role=None,
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.CONFLICT
    assert assessment.resolved_role is None
    assert assessment.reasons == ("CONTEXT_AMBIGUOUS",)


def test_insufficient_when_context_not_found():
    evidence = _make_evidence(
        validation=_valid_phone(),
        status=ContextStatus.NOT_FOUND,
        role=None,
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.INSUFFICIENT
    assert assessment.resolved_role is None
    assert assessment.reasons == ("CONTEXT_ROLE_NOT_FOUND",)


def test_insufficient_when_validation_missing():
    evidence = _make_evidence(
        validation=None,
        role="CONTACT_PHONE",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.INSUFFICIENT
    assert assessment.resolved_role is None
    assert assessment.reasons == ("VALIDATION_MISSING",)


def test_insufficient_when_role_schema_missing():
    evidence = _make_evidence(
        validation=_valid_phone(),
        role="UNKNOWN_ROLE",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.INSUFFICIENT
    assert assessment.resolved_role is None
    assert assessment.reasons == ("ROLE_SCHEMA_NOT_FOUND",)


def test_conflict_when_role_matches_but_validation_invalid():
    # PHONE_NUMBER + INVALID + CONTACT_PHONE
    evidence = _make_evidence(
        entity_type="PHONE_NUMBER",
        validation=_invalid_phone(),
        role="CONTACT_PHONE",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.CONFLICT
    assert assessment.resolved_role is None
    assert assessment.reasons == (
        "ROLE_MATCHES_ENTITY_BUT_VALIDATION_INVALID",
    )


def test_conflict_when_valid_entity_conflicts_with_field_role():
    # EMAIL_ADDRESS + VALID + CONTACT_PHONE
    evidence = _make_evidence(
        entity_type="EMAIL_ADDRESS",
        validation=_valid_email(),
        role="CONTACT_PHONE",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.CONFLICT
    assert assessment.resolved_role is None
    assert assessment.reasons == (
        "VALID_ENTITY_CONFLICTS_WITH_FIELD_ROLE",
    )


def test_conflict_when_phone_valid_on_booking_reference():
    # PHONE_NUMBER + VALID + BOOKING_REFERENCE (tuple rỗng)
    evidence = _make_evidence(
        entity_type="PHONE_NUMBER",
        validation=_valid_phone(),
        role="BOOKING_REFERENCE",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.CONFLICT
    assert assessment.resolved_role is None
    assert assessment.reasons == (
        "VALID_ENTITY_CONFLICTS_WITH_FIELD_ROLE",
    )


def test_contradicted_when_detection_rejected_by_validation_and_context():
    # PHONE_NUMBER + INVALID + BOOKING_REFERENCE
    evidence = _make_evidence(
        entity_type="PHONE_NUMBER",
        validation=_invalid_phone(),
        role="BOOKING_REFERENCE",
    )

    assessment = aggregate_candidate_evidence(evidence)

    assert assessment.status == EvidenceStatus.CONTRADICTED
    assert assessment.resolved_role == "BOOKING_REFERENCE"
    assert assessment.reasons == (
        "DETECTION_CONTRADICTED_BY_VALIDATION_AND_CONTEXT",
    )
