from datetime import date
from pydantic import BaseModel


# Dùng Pydantic BaseModel (bỏ @dataclass)
class IngestMetadata(BaseModel):
    source: str
    unit: str
    tier: str
    species: str
    section: str  # Có 7 trường dữ liệu
    ingest_date: date
    pii_ok: bool
    mapping_key: str | None = None


import re


def quality_check(text: str, min_chars: int, max_garble_ratio: float) -> bool:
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

        # Đủ 7 tham số: source, unit, tier, species, section, ingest_date, pii_ok
        meta = IngestMetadata(
            source="path",
            unit="page_0",
            tier="T2",
            species="digital",
            section="main_section",  # Đã bổ sung trường 'section'
            ingest_date=date.today(),
            pii_ok=is_ok,
        )

        # In kết quả ra màn hình
        print(f"Text: '{text}' -> OK: {is_ok}")
        print(meta, "\n")
