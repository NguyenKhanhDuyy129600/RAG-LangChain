from presidio_analyzer import RecognizerResult

from ingestion.pii.evidence import CandidateBatchEvidence
from ingestion.pii.context.provider import build_field_context_evidences
from ingestion.pii.validator import validate_candidate


def test_build_candidate_evidence_list():
    text = "Số điện thoại khách 0901234567 Mã phiếu đặt lịch BK-001"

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

    contexts = build_field_context_evidences(
        text,
        "clinic_booking",
        candidates,
    )
    candidate_evidence_list = []

    for candidate, context_result in zip(candidates, contexts):
        validation_result = validate_candidate(
            text,
            candidate,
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
