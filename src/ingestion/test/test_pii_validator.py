from types import SimpleNamespace

import pytest

from ingestion.pii.pii_analyzer import analyze_pii, create_analyzer
from ingestion.pii.pii_validator import StatusResult, validate_candidate, validate_phone


def fake_candidate(text: str, span: str | None = None) -> SimpleNamespace:
    if span is None:
        return SimpleNamespace(start=0, end=len(text))
    start = text.index(span)
    return SimpleNamespace(start=start, end=start + len(span))


def test_validate_phone_parse_success():
    text = "0833736809"
    result = validate_phone(text, fake_candidate(text))
    assert result.status == StatusResult.VALID
    assert result.reason is None
    assert result.detail is not None
    assert result.detail.is_possible is True
    assert result.detail.is_valid is True
    assert result.detail.number_type == "MOBILE"


def test_validate_phone_parse_fails():
    text = "abc"
    result = validate_phone(text, fake_candidate(text))
    assert result.status == StatusResult.INVALID
    assert result.normalized is None
    assert result.detail is None
    assert result.reason == ["PHONE_PARSE_ERROR"]


@pytest.mark.parametrize(
    "text, reason, is_possible",
    [
        ("0123456789", ["PHONE_NOT_VALID"], True),
        ("123", ["PHONE_NOT_POSSIBLE"], False),
    ],
)
def test_validate_phone_invalid_number(text, reason, is_possible):
    result = validate_phone(text, fake_candidate(text))
    assert result.status == StatusResult.INVALID
    assert result.normalized is None
    assert result.reason == reason
    assert result.detail is not None
    assert result.detail.is_possible is is_possible
    assert result.detail.is_valid is False


@pytest.mark.parametrize("text", ["0833736809", "+84833736809"])
def test_validate_phone_normalizes_to_e164(text):
    result = validate_phone(text, fake_candidate(text))
    assert result.status == StatusResult.VALID
    assert result.normalized == "+84833736809"
    assert result.reason is None


def test_validate_phone_uses_candidate_span_only():
    text = "Order 123456: phone 0833736809; total 35000000"
    result = validate_phone(text, fake_candidate(text, "0833736809"))
    assert result.status == StatusResult.VALID
    assert result.normalized == "+84833736809"


@pytest.fixture(scope="module")
def analyzer():
    return create_analyzer()


def test_validate_candidate_routes_phone_and_email(analyzer):
    text = "phone: 0838371623, email: nguyenkhanhduy0907@gmail.com"
    results = analyze_pii(text, analyzer, ["PHONE_NUMBER", "EMAIL_ADDRESS"])

    found = {}
    for r in results:
        output = validate_candidate(text, r)
        assert output is not None
        assert output.status == StatusResult.VALID
        found[r.entity_type] = output

    assert set(found) == {"PHONE_NUMBER", "EMAIL_ADDRESS"}
    assert found["PHONE_NUMBER"].normalized == "+84838371623"
    assert found["EMAIL_ADDRESS"].normalized == "nguyenkhanhduy0907@gmail.com"


def test_validate_candidate_returns_none_for_unknown_entity():
    text = "Nguyen Van A"
    candidate = SimpleNamespace(entity_type="PERSON", start=0, end=len(text))
    assert validate_candidate(text, candidate) is None