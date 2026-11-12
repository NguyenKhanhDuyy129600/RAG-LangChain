# Detect PII candidates from extracted text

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
    results = analyzer.analyze(
        text,
        language="en",
        return_decision_process=True,
        entities=entities
    )
    return results
    
def configure_analyzer(analyzer):
    analyzer.registry.remove_recognizer("PhoneRecognizer")
    analyzer.registry.add_recognizer(
        PhoneRecognizer(
            supported_regions=["VN"],
            context=PhoneRecognizer.CONTEXT + CONTEXT_VN_PHONE,
        )
    )
    return analyzer


def create_analyzer() -> AnalyzerEngine:
    return configure_analyzer(AnalyzerEngine())
