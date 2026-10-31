
from typing import Optional
from enum import Enum

from pydantic import BaseModel


class PIIAction(str, Enum):
    TOKENIZE = "TOKENIZE"
    KEEP = "KEEP"
    REVIEW = "REVIEW"


class PIIDecisionResult(BaseModel):
    candidate: str
    action: PIIAction
    reason: Optional[str] = None


# Ngưỡng thử nghiệm, chưa phải production threshold
SCORE_THRESHOLDS = {
    "EMAIL_ADDRESS": 0.8,
    "PHONE_NUMBER": 0.7,
}

# Chỉ chứa số điện thoại công khai đã được xác minh
ALLOWLIST = {
    "1800.0000",
    "1900.8811",
}


def decide_pii(
    candidate: str,
    entity_type: str,
    score: float,
    is_allowlisted: bool = False,
) -> PIIDecisionResult:

    # 1. Allowlist đã xác minh
    if entity_type == "PHONE_NUMBER" and is_allowlisted is True:
        return PIIDecisionResult(
            candidate=candidate,
            action=PIIAction.KEEP,
            reason="VERIFIED_PUBLIC_PHONE"
        )

    # 2. Kiểm tra ngưỡng theo từng entity
    threshold = SCORE_THRESHOLDS.get(entity_type)

    if threshold is not None and score >= threshold:
        return PIIDecisionResult(
            candidate=candidate,
            action=PIIAction.TOKENIZE,
            reason="CONFIDENCE_ABOVE_THRESHOLD"
        )

    # 3. Không đủ căn cứ
    return PIIDecisionResult(
        candidate=candidate,
        action=PIIAction.REVIEW,
        reason="INSUFFICIENT_EVIDENCE"
    )
