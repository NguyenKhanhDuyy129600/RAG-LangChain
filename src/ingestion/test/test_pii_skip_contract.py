import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from presidio_analyzer import AnalyzerEngine

from ingestion.pii.pii_analyzer import analyze_pii, configure_analyzer
from ingestion.pii.pii_policy import PIIAction
from ingestion.pii.pii_validator import StatusResult, ValidateCandidateResult, validate_candidate


def load_dispatcher():
    path = Path(__file__).resolve().parents[1] / "dispatcher_pdf.py"
    spec = importlib.util.spec_from_file_location("dispatcher_pdf", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def dispatcher():
    return load_dispatcher()


@pytest.fixture(scope="module")
def analyzer():
    return configure_analyzer(AnalyzerEngine())


def detections(text, analyzer, entities):
    return analyze_pii(text, analyzer, entities)


def test_phone_detection_uses_phone_validation(analyzer):
    text = "SĐT: 0833736809"
    found = detections(text, analyzer, ["PHONE_NUMBER"])
    phones = [item for item in found if item.entity_type == "PHONE_NUMBER"]
    assert phones
    result = validate_candidate(text, phones[0])
    assert isinstance(result, ValidateCandidateResult)
    assert result.status == StatusResult.VALID
    assert result.detail.number_type == "MOBILE"


def test_email_detection_uses_email_validation(analyzer):
    text = "Email: test@gmail.com"
    found = detections(text, analyzer, ["EMAIL_ADDRESS"])
    emails = [item for item in found if item.entity_type == "EMAIL_ADDRESS"]
    assert emails
    result = validate_candidate(text, emails[0])
    assert isinstance(result, ValidateCandidateResult)
    assert result.status == StatusResult.VALID
    assert result.detail.syntax_valid is True


def test_credit_card_without_validator_is_not_invalid():
    text = "4111111111111111"
    candidate = SimpleNamespace(
        entity_type="CREDIT_CARD",
        start=0,
        end=len(text),
    )
    assert validate_candidate(text, candidate) is None


def test_validation_result_has_no_policy_action():
    text = "0833736809"
    candidate = SimpleNamespace(
        entity_type="PHONE_NUMBER",
        start=0,
        end=len(text),
    )
    result = validate_candidate(text, candidate)
    assert set(ValidateCandidateResult.model_fields) == {
        "status",
        "normalized",
        "detail",
        "reason",
    }
    assert result.status in {StatusResult.VALID, StatusResult.INVALID}
    assert result.status not in set(PIIAction)


def test_skip_logic_unchanged(dispatcher, analyzer):
    source = Path("customer.pdf")

    hotline = dispatcher.pii_skip_result(
        "Hotline: 1800.0000",
        source,
        "digital",
        "T1",
        "FREE/ms",
        0,
        analyzer,
        dispatcher.PII_TYPES,
    )
    assert hotline is None

    phone = dispatcher.pii_skip_result(
        "SĐT: 0833736809",
        source,
        "digital",
        "T1",
        "FREE/ms",
        0,
        analyzer,
        dispatcher.PII_TYPES,
    )
    assert phone is not None
    assert phone.ok is False
    assert phone.skip_reason == "pii"
    assert phone.document is None

    invalid_text = "SĐT: 0123456789"
    invalid_found = detections(invalid_text, analyzer, ["PHONE_NUMBER"])
    assert invalid_found
    invalid_validation = validate_candidate(invalid_text, invalid_found[0])
    assert invalid_validation.status == StatusResult.INVALID

    invalid_phone = dispatcher.pii_skip_result(
        invalid_text,
        source,
        "digital",
        "T1",
        "FREE/ms",
        0,
        analyzer,
        dispatcher.PII_TYPES,
    )
    assert invalid_phone is not None
    assert invalid_phone.skip_reason == "pii"
