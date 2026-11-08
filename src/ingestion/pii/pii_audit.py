from ingestion.pii.candidate_evidence import CandidateEvidence


MASK_RULES = {
    "PHONE_NUMBER": {"keep_prefix": 2, "keep_suffix": 2},
    "EMAIL_ADDRESS": {"keep_prefix": 1, "keep_suffix": 0, "at_domain": True},
    "DEFAULT": {"keep_prefix":3, "keep_suffix":3},
}

def mask_value(raw: str, entity_type: str) -> str:
    raw = raw.strip()
    rule = MASK_RULES.get(entity_type, MASK_RULES["DEFAULT"])
    if rule.get("at_domain") and "@" in raw:
        local, _, domain = raw.partition("@")
        visible = local[: rule["keep_prefix"]]
        return f"{visible}***@{domain}"
    prefix = rule["keep_prefix"]
    suffix = rule["keep_suffix"]
    if len(raw) <= prefix + suffix:
        return "*" * len(raw)
    middle = len(raw) - prefix - suffix
    return raw[:prefix] + ("*" * middle) + raw[-suffix:]

    

def build_safe_audit_record(
    text: str,
    evidence: CandidateEvidence,
    ) -> dict: 
    
    candidate = evidence.candidate
    validation = evidence.validation
    context = evidence.context

    label_text = None
    raw = text[candidate.start:candidate.end]

    if context.label_start is not None and context.label_end is not None:
        label_text = text[context.label_start:context.label_end]
    pii_masked = mask_value(raw, candidate.entity_type)
    return {
        "entity_type": candidate.entity_type,
        "label_text": label_text,
        "value_masked": pii_masked,
        "candidate_start": candidate.start,
        "candidate_end": candidate.end,
        "score": candidate.score,
        "validation_status": None if validation is None else validation.status.value,
        "validation_reason": None if validation is None else validation.reason,
        "context_status": context.status.value,
        "context_provider": context.provider.value,
        "role": context.role,
        "context_reason": context.reason,
    }


if __name__ == "__main__":
    from pprint import pprint

    from presidio_analyzer import RecognizerResult

    from ingestion.pii.candidate_evidence import CandidateEvidence
    from ingestion.pii.context.field_context_provider import (
        build_field_context_evidence,
    )
    from ingestion.pii.context.field_extractor import build_field_regions
    from ingestion.pii.context.field_registry import find_label_matches
    from ingestion.pii.pii_validator import validate_candidate

    text = "Số điện thoại khách 0901234567 Email: a.nguyen@gmail.com"

    labels = find_label_matches(text, "clinic_booking")
    regions = build_field_regions(text, labels)

    candidates = [
        RecognizerResult("PHONE_NUMBER", 20, 30, 0.85),
        RecognizerResult(
            "EMAIL_ADDRESS",
            text.index("a.nguyen@gmail.com"),
            text.index("a.nguyen@gmail.com") + len("a.nguyen@gmail.com"),
            0.9,
        ),
        RecognizerResult("PHONE_NUMBER", 0, 19, 0.4),
    ]

    for candidate in candidates:
        evidence = CandidateEvidence(
            candidate=candidate,
            validation=validate_candidate(text, candidate),
            context=build_field_context_evidence(candidate, regions),
        )
        print("raw =", repr(text[candidate.start:candidate.end]))
        pprint(build_safe_audit_record(text, evidence), sort_dicts=False)
        print("---")
