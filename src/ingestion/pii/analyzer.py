"""PII candidate detection via Microsoft Presidio.

Wraps AnalyzerEngine with Vietnam-specific phone context so that
recognition quality matches local document conventions.
"""

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.predefined_recognizers import PhoneRecognizer
import phonenumbers


CONTEXT_VN_PHONE = [
    "sđt",
    "sdt",
    "điện thoại",
    "dien thoai",
    "di động",
    "di dong",
    "số điện thoại",
    "so dien thoai",
    "hotline",
    "liên hệ",
    "lien he",
    "gọi",
    "goi",
]


def analyze_pii(
    text: str,
    analyzer: AnalyzerEngine,
    entities: list[str] | None
) -> list:
    """Detect PII candidates in `text` restricted to `entities`.

    Returns Presidio RecognizerResult objects ordered by position.
    """
    results = analyzer.analyze(
        text,
        language="en",
        return_decision_process=True,
        entities=entities
    )
    return results
    
def configure_analyzer(analyzer):
    """Replace the default phone recognizer with a VN-region aware one."""
    analyzer.registry.remove_recognizer("PhoneRecognizer")
    analyzer.registry.add_recognizer(
        PhoneRecognizer(
            supported_regions=["VN"],
            context=PhoneRecognizer.CONTEXT + CONTEXT_VN_PHONE,
        )
    )
    return analyzer


def create_analyzer() -> AnalyzerEngine:
    """Build a configured AnalyzerEngine ready for PII detection."""
    return configure_analyzer(AnalyzerEngine())
