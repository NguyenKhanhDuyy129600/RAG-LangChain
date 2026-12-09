"""Aggregate detection, validation, and context evidence per candidate."""

from dataclasses import dataclass
from enum import Enum

from presidio_analyzer import RecognizerResult

from ingestion.pii.context.evidence import (
    ContextEvidence,
    ContextStatus,
)
from ingestion.pii.context.registry import (
    ROLE_ENTITY_COMPATIBILITY,
)
from ingestion.pii.validator import (
    ValidateCandidateResult,
    ValidateStatus,
)


@dataclass(frozen=True)
class CandidateBatchEvidence:
    candidate: RecognizerResult
    validation: ValidateCandidateResult | None
    context: ContextEvidence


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


def aggregate_candidate_evidence(
    evidence: CandidateBatchEvidence,
) -> EvidenceAssessment:
    """Assess one CandidateBatchEvidence into a single EvidenceAssessment.

    Combines three signals for a single candidate occurrence:
    detection (candidate), deterministic validation, and field context.
    """

    candidate = evidence.candidate
    validation = evidence.validation
    context = evidence.context

    # Multiple FieldRegions claim the same candidate.
    if context.status == ContextStatus.AMBIGUOUS:
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.CONFLICT,
            resolved_role=None,
            reasons=(
                "CONTEXT_AMBIGUOUS",
            ),
        )

    # The context provider found no field role for this candidate.
    if (
        context.status != ContextStatus.MATCHED
        or context.role is None
    ):
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.INSUFFICIENT,
            resolved_role=None,
            reasons=(
                "CONTEXT_ROLE_NOT_FOUND",
            ),
        )

    # This entity type has no registered validator.
    if validation is None:
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.INSUFFICIENT,
            resolved_role=None,
            reasons=(
                "VALIDATION_MISSING",
            ),
        )

    role = context.role

    # None means the role is not declared in the schema.
    expected_entities = ROLE_ENTITY_COMPATIBILITY.get(role)

    if expected_entities is None:
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.INSUFFICIENT,
            resolved_role=None,
            reasons=(
                "ROLE_SCHEMA_NOT_FOUND",
            ),
        )

    entity_matches_role = (
        candidate.entity_type in expected_entities
    )

    validation_is_valid = (
        validation.status == ValidateStatus.VALID
    )

    validation_is_invalid = (
        validation.status == ValidateStatus.INVALID
    )

    if validation.status == ValidateStatus.NOT_APPLICABLE:
        if entity_matches_role:
            return EvidenceAssessment(
                evidence=evidence,
                status=EvidenceStatus.SUPPORTED,
                resolved_role=role,
                reasons=(
                    "NON_DETERMINISTIC_ENTITY_SUPPORTED_BY_CONTEXT",
                ),
            )

        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.CONFLICT,
            resolved_role=None,
            reasons=(
                "NON_DETERMINISTIC_ENTITY_CONFLICTS_WITH_FIELD_ROLE",
            ),
        )
    # Happy path: PHONE_NUMBER + VALID + CONTACT_PHONE.
    if entity_matches_role and validation_is_valid:
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.SUPPORTED,
            resolved_role=role,
            reasons=(
                "ENTITY_VALIDATION_CONTEXT_AGREE",
            ),
        )

    # Detection and context agree on the role, but the validator rejects it.
    #
    # Example: PHONE_NUMBER + INVALID + CONTACT_PHONE.
    if entity_matches_role and validation_is_invalid:
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.CONFLICT,
            resolved_role=None,
            reasons=(
                "ROLE_MATCHES_ENTITY_BUT_VALIDATION_INVALID",
            ),
        )

    # Detection and validation agree, but the context points to another role.
    #                                                            
    # Examples:
    #   EMAIL_ADDRESS + VALID + CONTACT_PHONE
    #   PHONE_NUMBER + VALID + BOOKING_REFERENCE
    if not entity_matches_role and validation_is_valid:
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.CONFLICT,
            resolved_role=None,
            reasons=(
                "VALID_ENTITY_CONFLICTS_WITH_FIELD_ROLE",
            ),
        )

    # The validator contradicts the detector and context resolves to a
    # different role.
    #
    # Example: PHONE_NUMBER + INVALID + BOOKING_REFERENCE.
    if not entity_matches_role and validation_is_invalid:
        return EvidenceAssessment(
            evidence=evidence,
            status=EvidenceStatus.CONTRADICTED,
            resolved_role=role,
            reasons=(
                "DETECTION_CONTRADICTED_BY_VALIDATION_AND_CONTEXT",
            ),
        )

    # Guard for validation statuses that are not yet supported.
    return EvidenceAssessment(
        evidence=evidence,
        status=EvidenceStatus.INSUFFICIENT,
        resolved_role=None,
        reasons=(
            "VALIDATION_STATUS_NOT_SUPPORTED",
        ),
    )
