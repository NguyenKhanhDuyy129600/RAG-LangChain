import unicodedata
from jiwer import cer
from docling.document_converter import DocumentConverter 
from pathlib import Path

def to_nfc(content: str) -> str:
    return unicodedata.normalize("NFC", content)

def ocr_scan(path: Path, converter) -> str:
    path = Path(path)
    result = converter.convert(path)
    return result.document.export_to_markdown()

def cer_against_gold(ref, hyp) -> float:
    return (cer(ref, hyp) * 100)
