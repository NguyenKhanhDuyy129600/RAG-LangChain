"""Ingestion metadata model and text quality gate."""

from datetime import date

from pydantic import BaseModel


class IngestMetadata(BaseModel):
    """Provenance and processing status for an ingested unit."""

    source: str
    unit: str
    tier: str
    species: str
    section: str
    ingest_date: date
    pii_ok: bool
    mapping_key: str | None = None


def quality_check(text: str, min_chars: int, max_garble_ratio: float) -> bool:
    """Return True when text is long enough and not mostly replacement chars.

    Args:
        text: Extracted text to evaluate.
        min_chars: Minimum stripped length required.
        max_garble_ratio: Maximum allowed ratio of ``U+FFFD`` characters.
    """
    cleaned_text = text.strip()

    if not cleaned_text or len(cleaned_text) < min_chars:
        return False
    special_char_count = 0
    for char in text:
        if char == "�":
            special_char_count += 1

    garble_ratio = special_char_count / len(cleaned_text)

    if garble_ratio > max_garble_ratio:
        return False

    return True


if __name__ == "__main__":
    texts = [
        "",
        "helloooo",
        "$$@#!Duy@#$$",
        "##$ Khánh Duy 12345667adadada12444",
        "hehe",
    ]

    for text in texts:
        is_ok = quality_check(text, min_chars=20, max_garble_ratio=0.1)

        meta = IngestMetadata(
            source="path",
            unit="page_0",
            tier="T2",
            species="digital",
            section="main_section",
            ingest_date=date.today(),
            pii_ok=is_ok,
        )

        print(f"Text: '{text}' -> OK: {is_ok}")
        print(meta, "\n")
