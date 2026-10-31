from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.predefined_recognizers import PhoneRecognizer
import pymupdf
from pathlib import Path


def analyze_pii(text: str, analyzer, PII_TYPES) -> list:
    results = analyzer.analyze(
        text,
        language="en",
        entities=PII_TYPES,
        return_decision_process=True,
    )

    for result in results:
        explanation = result.analysis_explanation
        if result.entity_type in PII_TYPES:
            print({
                "text ": text[result.start:result.end],
                "entity_type": result.entity_type,
                "start": result.start,
                "end": result.end,
                "score": result.score,
                "recognizer": result.recognition_metadata.get(
                    "recognizer_name"
                ),
                "original_score": getattr(
                    explanation, "original_score", None
                ),
                "score_context_improvement": getattr(
                    explanation, "score_context_improvement", None
                ),
                "supportive_context_word": getattr(
                    explanation, "supportive_context_word", None
                ),
                "validation_result": getattr(
                    explanation, "validation_result", None
                ),
                "textual_explanation": getattr(
                    explanation, "textual_explanation", None
                ),
            })

    return results

def configure_analyzer(analyzer):
    analyzer.registry.remove_recognizer("PhoneRecognizer")
    analyzer.registry.add_recognizer(
        PhoneRecognizer(supported_regions=["VN"])
    )
    return analyzer

def has_pii(results: list, pii_types: list) -> bool:
    # return any(r.entity_pii in pii_type for r in results)
    for r in results:
        if r.entity_type in pii_types:
           return True 
    return False

def get_text_pdf(path: Path) -> str:
    file = Path(path)
    with pymupdf.open(path) as doc:
        return "\n".join(page.get_text().strip() for page in doc)

if __name__ == "__main__":

    analyzer = configure_analyzer(AnalyzerEngine())
    PII_TYPES = {
        "PHONE_NUMBER",
        "EMAIL_ADDRESS",
        "CREDIT_CARD",
    }

    samples = [
        "Giá khám: 350.000 VNĐ",
        "Giá dịch vụ: 450.000 VNĐ",
        "SĐT khách hàng: 0901234567",
        "Liên hệ: +84 901 234 567",
        "Hotline: 1800.0000",
        "Liên hệ: lan.nguyen.demo@gmail.com"
    ]
    for t in samples:
        result = analyze_pii(t, analyzer, PII_TYPES)
        print("\n")