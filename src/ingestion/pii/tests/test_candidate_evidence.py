from presidio_analyzer import RecognizerResult

from ingestion.pii.candidate_evidence import CandidateBatchEvidence
from ingestion.pii.context.context_evidence import ContextStatus
from ingestion.pii.context.field_context_provider import build_field_context_evidence, find_matching_regions
from ingestion.pii.context.field_registry import find_label_matches
from ingestion.pii.context.field_extractor import build_field_regions
from ingestion.pii.context.field_region import FieldRegion
from ingestion.pii.pii_validator import ValidateStatus, validate_candidate


def test_build_candidate_evidence_list():
    text = "Số điện thoại khách 0901234567 Mã phiếu đặt lịch BK-001"

    labels = find_label_matches(text, "clinic_booking")
    candidates = [
        RecognizerResult(
            entity_type="PHONE_NUMBER",
            start=20,
            end=30,
            score=0.85,
        ),
        RecognizerResult(
            entity_type="PHONE_NUMBER",
            start=49,
            end=55,
            score=0.4,
        ),
        RecognizerResult(
            entity_type="PHONE_NUMBER",
            start=0,
            end=19,
            score=0.4,
        ),
    ]

    regions = build_field_regions(text, labels)
    candidate_evidence_list = []

    for candidate in candidates:
        validation_result = validate_candidate(
            text,
            candidate,
        )

        context_result = build_field_context_evidence(
            candidate,
            regions,
        )

        candidate_evidence = CandidateBatchEvidence(
            candidate=candidate,
            validation=validation_result,
            context=context_result,
        )

        candidate_evidence_list.append(
            candidate_evidence
        )

    return candidate_evidence_list


if __name__ == "__main__":
    result = test_build_candidate_evidence_list()
    for item in result:
        print(item)
        print("---")

