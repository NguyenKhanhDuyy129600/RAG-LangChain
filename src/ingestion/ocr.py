import unicodedata
from jiwer import cer
from pathlib import Path
from ingestion.normalized_document import NormalizedDocument

def to_nfc(content: str) -> str:
    return unicodedata.normalize("NFC", content)

def ocr_scan(path: Path, page_num: int, converter) -> NormalizedDocument:
    path = Path(path)

    result = converter.convert(
        path,
        page_range=(page_num + 1, page_num + 1)
    )
    markdown = result.document.export_to_markdown()
    normalized_text = to_nfc(markdown)
    return NormalizedDocument(
        normalized_text, str(path), page_num, "ocr"
    )

def cer_against_gold(ref, hyp) -> float:
    return (cer(ref, hyp) * 100)
