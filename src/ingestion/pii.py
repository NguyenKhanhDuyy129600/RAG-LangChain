from presidio_analyzer import AnalyzerEngine
import pymupdf
from pathlib import Path


def analyze_pii(text: str, analyzer) -> list:
    return analyzer.analyze(text, language="en")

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
    analyzer = AnalyzerEngine()
    PII_TYPES = {
        "PHONE_NUMBER",
        "EMAIL_ADDRESS",
        "CREDIT_CARD",
    }
    doc = get_text_pdf("data/raw/A8/clinic_phieu_khach_co_pii.pdf")
    listentity = analyze_pii(doc, analyzer)
    print(has_pii(listentity, PII_TYPES))
    for l in listentity:
        print(l) 