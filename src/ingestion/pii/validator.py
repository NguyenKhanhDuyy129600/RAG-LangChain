"""Deterministic validators for PII candidate spans."""

import phonenumbers
from typing import Optional
from email_validator import ( 
    validate_email as validate_email_address,
    EmailNotValidError,
)
from pydantic import BaseModel
from enum import Enum


class ValidateStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class PhoneDetail(BaseModel):
    is_possible: bool
    is_valid: bool
    number_type: str

class EmailDetail(BaseModel):
    syntax_valid: bool


class ValidateCandidateResult(BaseModel):
    status: ValidateStatus
    normalized: Optional[str] = None
    detail: PhoneDetail | EmailDetail | None = None
    reason: Optional[list[str]] = None


def validate_email(text, candidate) -> ValidateCandidateResult:
    """Check email syntax only; deliverability is intentionally skipped."""
    value = text[candidate.start:candidate.end]
    try:
        validated = validate_email_address(value, check_deliverability=False)
        return ValidateCandidateResult(
            status=ValidateStatus.VALID,
            normalized=validated.normalized,
            detail=EmailDetail(syntax_valid=True),
            reason=None,
        )
    except EmailNotValidError:
        return ValidateCandidateResult(
            status=ValidateStatus.INVALID,
            normalized=None,
            detail=EmailDetail(syntax_valid=False),
            reason=["EMAIL_INVALID_SYNTAX"],
        )

def validate_phone(text: str, candidate) -> ValidateCandidateResult:
    """Validate a phone candidate against Vietnamese numbering rules."""
    value = text[candidate.start:candidate.end].strip()

    try:
        num = phonenumbers.parse(value, "VN")

    except phonenumbers.NumberParseException:
        return ValidateCandidateResult(
            status=ValidateStatus.INVALID,
            normalized=None,
            detail=None,
            reason=["PHONE_PARSE_ERROR"],
        )

    is_possible = phonenumbers.is_possible_number(num)
    is_valid = phonenumbers.is_valid_number(num)

    number_type = phonenumbers.PhoneNumberType.to_string(
        phonenumbers.number_type(num)
    )

    if is_valid:
        status = ValidateStatus.VALID
        normalized = phonenumbers.format_number(
            num,
            phonenumbers.PhoneNumberFormat.E164,
        )
        reason = None

    else:
        status = ValidateStatus.INVALID
        normalized = None

        if not is_possible:
            reason = ["PHONE_NOT_POSSIBLE"]
        else:
            reason = ["PHONE_NOT_VALID"]

    return ValidateCandidateResult(
        status=status,
        normalized=normalized,
        detail=PhoneDetail(
            is_possible=is_possible,
            is_valid=is_valid,
            number_type=number_type,
        ),
        reason=reason,
    )

def validate_person(
    text: str,
    candidate,
) -> ValidateCandidateResult:
    """Person names have no deterministic validator; only emptiness is checked."""
    value = text[candidate.start:candidate.end].strip()

    if value == "":
        return ValidateCandidateResult(
            status=ValidateStatus.INVALID,
            normalized=None,
            detail=None,
            reason=["PERSON_EMPTY"],
        )

    return ValidateCandidateResult(
        status=ValidateStatus.NOT_APPLICABLE,
        normalized=None,
        detail=None,
        reason=["NO_DETERMINISTIC_PERSON_VALIDATOR"],
    )


VALIDATORS = {
    "PHONE_NUMBER": validate_phone,
    "EMAIL_ADDRESS": validate_email,
    "PERSON": validate_person,
}


def validate_candidate(text, candidate) -> ValidateCandidateResult | None:
    """Dispatch to the entity-specific validator; None when unsupported."""
    validator = VALIDATORS.get(candidate.entity_type)

    if validator is None: 
        return None
    return validator(text, candidate)


if __name__ == "__main__":
    from types import SimpleNamespace
    from ingestion.pii.analyzer import analyze_pii, create_analyzer

    text = """
        SĐT: 0833736890
        SĐT: +84833736890
        Giá: 350.000
        Email: test@gmail.com
        Email: not-an-email
        Tên: Nguyen Van A
    """
    unknown_span = "Nguyen Van A"

    analyzer = create_analyzer()
    results = list(analyze_pii(
        text,
        analyzer,
        ["PHONE_NUMBER", "EMAIL_ADDRESS"],
    ))
    start = text.index(unknown_span)
    results.append(SimpleNamespace(
        entity_type="PERSON",
        start=start,
        end=start + len(unknown_span),
    ))

    for r in results:
        span = text[r.start:r.end]
        result = validate_candidate(text, r)
        print(r.entity_type, repr(span), "->", result)
        print("=====")
