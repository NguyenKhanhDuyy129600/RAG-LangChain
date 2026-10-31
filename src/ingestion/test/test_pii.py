from ingestion.pii.pii_analyzer import create_analyzer, analyze_pii
from ingestion.pii.pii_policy import decide_pii, PIIAction
import pytest


def detect_entity_types(text: str, analyzer) -> set:
    results = analyze_pii(text, analyzer, entities=None)
    found = set()
    for r in results:
        found.add(r.entity_type)
    return found


@pytest.fixture(scope="module")
def analyzer():
    return create_analyzer()

def test_decide():
    decision = decide_pii(
        candidate="1800.0000",
        entity_type="PHONE_NUMBER",
        score=0.75,
        is_allowlisted=True,
    )
    assert decision.action == PIIAction.KEEP

# def test_detects_phone_and_email(analyzer):
#     text = """
#     SĐT: 0833736809
#     Email: test@gmail.com
#     """
#     found = detect_entity_types(text, analyzer)
#     assert "PHONE_NUMBER" in found
#     assert "EMAIL_ADDRESS" in found

# def test_detects_stranger_data(analyzer):
#     text = """
#     Giá tiền: 350.000 VND
#     """
#     found = detect_entity_types(text, analyzer)
#     assert "PHONE_NUMBER" not in found





