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

# Số công khai đã xác minh (không allowlist chỉ vì label "Hotline").
PII_ALLOWLIST: set[str] = {
    "1800.0000",
    "1900.8811",
}

FIELD_REGISTRY: dict[str, tuple[FieldRule, ...]] = {
    "clinic_booking": (
        FieldRule(
            role="CONTACT_PHONE",
            aliases=(
                "số điện thoại khách",
                "điện thoại liên hệ",
                "số điện thoại",
                "sđt khách",
                "điện thoại",
                "đin thoi",
                "liên hệ",
                "phone",
                "contact",
                "number",
            ),
        ),
        FieldRule(
            role="CONTACT_EMAIL",
            aliases=(
                "địa chỉ email khách",
                "email liên hệ",
                "email khách",
                "địa chỉ email",
                "địa chỉ mail",
                "thư điện tử",
                "thư diện tử",
                "e-mail",
                "email",
                "mail",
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
        FieldRule(
            role="CUSTOMER_NAME",
            aliases=(
                "họ và tên khách hàng",
                "họ tên khách hàng",
                "tên khách hàng",
                "họ và tên khách",
                "họ tên khách",
                "tên bệnh nhân",
                "họ và tên",
                "khách hàng",
                "bệnh nhân",
                "họ tên",
                "tên khách",
                "full name",
                "patient name",
                "customer name",
                "name",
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
