import re
from dataclasses import dataclass


@dataclass(frozen=True)
class FieldRule:
    role: str
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class LabelMatch:
    text: str
    role: str
    start: int
    end: int

PII_ALLOWLIST: 

FIELD_REGISTRY: dict[str, tuple[FieldRule, ...]] = {
    "clinic_booking": (
        FieldRule(
            role="CONTACT_PHONE",
            aliases=(
                "số điện thoại khách",
                "điện thoại liên hệ",
                "hotline khiếu nại",
                "hotline marketing",
                "hotline đặt lịch",
                "hotline đặt hifu",
                "số điện thoại",
                "hotline hifu",
                "sđt khách",
                "điện thoại",
                "đin thoi",
                "liên hệ",
                "hotline",
                "sđt",
            ),
        ),
        FieldRule(
            role="CLINIC_HOTLINE",
            aliases=(
                "hotline khiếu nại",
                "hotline marketing",
                "hotline đặt lịch",
                "hotline đặt hifu",
                "hotline hifu",
                "hotline",
            ),
        ),
        FieldRule(
            role="BOOKING_REFERENCE",
            aliases=(
                "mã phiếu đặt lịch",
                "mã định danh",
                "mã đnh danh",
                "mã bệnh nhân",
                "mã đặt lịch",
                "mã tham chiếu",
                "mã hóa đơn",
                "mã đặt chỗ",
                "mã hồ sơ",
                "mã hô sơ",
                "số phiếu",
                "lịch hẹn",
                "file-id",
                "mã đơn",
            ),
        ),
    ),
}


def find_label_matches(text: str, document_type: str) -> list[LabelMatch]:
    rules = FIELD_REGISTRY.get(document_type, ())
    found_matches: list[LabelMatch] = []

    for rule in rules:
        for alias in rule.aliases:
            pattern = rf"(?<!\w){re.escape(alias)}(?!\w)"

            for found in re.finditer(pattern, text, flags=re.IGNORECASE):
                found_matches.append(
                    LabelMatch(
                        text=found.group().strip(),
                        role=rule.role,
                        start=found.start(),
                        end=found.end(),
                    )
                )

    found_matches.sort(
        key=lambda item: (
            -(item.end - item.start),
            item.start,
        )
    )

    selected: list[LabelMatch] = []
    for current in found_matches:
        overlaps = any(
            current.start < old.end and old.start < current.end
            for old in selected
        )
        if not overlaps:
            selected.append(current)

    selected.sort(key=lambda item: item.start)
    return selected
