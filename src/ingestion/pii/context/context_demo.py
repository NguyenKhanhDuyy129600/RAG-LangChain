from types import SimpleNamespace

from ingestion.pii.context.field_context_provider import find_matching_regions
from ingestion.pii.context.field_extractor import build_field_regions
from ingestion.pii.context.field_registry import find_alias_mentions


if __name__ == "__main__":
    text = "Số điện thoại khách 0901234567 Mã phiếu đặt lịch BK-001"

    labels = find_alias_mentions(text, "clinic_booking")
    regions = build_field_regions(text, labels)

    phone = "0901234567"
    code = "BK-001"
    phone_start = text.index(phone)
    code_start = text.index(code)

    candidates = [
        SimpleNamespace(start=phone_start, end=phone_start + len(phone)),
        SimpleNamespace(start=code_start, end=code_start + len(code)),
        SimpleNamespace(start=0, end=19),
        SimpleNamespace(start=100, end=110),
    ]

    print("=== LABELS ===")
    for label in labels:
        print(label)

    print("=== REGIONS ===")
    for region in regions:
        print(
            region.role,
            "value=",
            repr(text[region.value_start:region.value_end]),
        )

    print("=== LINK ===")
    for candidate in candidates:
        value = text[candidate.start:candidate.end]
        matched = find_matching_regions(candidate, regions)

        if not matched:
            print(repr(value), "→ UNKNOWN")
        else:
            roles = [region.role for region in matched]
            print(repr(value), "→", roles)
