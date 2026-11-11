import re

from presidio_analyzer import RecognizerResult

from ingestion.pii.context.context_evidence import (
    ContextEvidence,
    ContextProvider,
    ContextStatus,
)
from ingestion.pii.context.field_registry import (
    FIELD_REGISTRY,
    FieldRule,
    LabelMatch,
)

MAX_LABEL_DISTANCE = 32
SEPARATOR_PATTERN = re.compile(r"[\s:=|*\-]*")


def build_field_context_evidences(
    text: str,
    document_type: str | None,
    candidates: list[RecognizerResult],
) -> list[ContextEvidence]:
    """
    Tìm Field Context cho từng candidate dựa trên alias mention
    và quan hệ vị trí trong text.

    Output giữ nguyên thứ tự với candidates:
        candidates[0] <-> contexts[0]
        candidates[1] <-> contexts[1]
    """
    rules = _get_field_rules(document_type)
    mentions = _collect_label_mentions(text, rules)
    return [
        _build_context_for_candidate(text, candidate, mentions)
        for candidate in candidates
    ]


def _get_field_rules(
    document_type: str | None,
) -> tuple[FieldRule, ...]:
    if document_type is None:
        return ()
    return FIELD_REGISTRY.get(document_type, ())


def _collect_label_mentions(
    text: str,
    rules: tuple[FieldRule, ...],
) -> list[LabelMatch]:
    found = _find_all_alias_matches(text, rules)
    return _dedupe_overlapping_mentions(found)


def _find_all_alias_matches(
    text: str,
    rules: tuple[FieldRule, ...],
) -> list[LabelMatch]:
    found_matches: list[LabelMatch] = []

    for rule in rules:
        for alias in rule.aliases:
            pattern = rf"(?<!\w){re.escape(alias)}(?!\w)"
            for found in re.finditer(
                pattern,
                text,
                flags=re.IGNORECASE,
            ):
                found_matches.append(
                    LabelMatch(
                        text=found.group().strip(),
                        role=rule.role,
                        start=found.start(),
                        end=found.end(),
                    )
                )

    return found_matches


def _dedupe_overlapping_mentions(
    found_matches: list[LabelMatch],
) -> list[LabelMatch]:
    """
    Loại alias ngắn nằm trong alias dài.

    Ví dụ: "số điện thoại" nằm trong "số điện thoại khách"
    → chỉ giữ alias dài hơn.
    """
    found_matches = sorted(
        found_matches,
        key=lambda item: (
            -(item.end - item.start),
            item.start,
        ),
    )

    mentions: list[LabelMatch] = []
    for current in found_matches:
        overlaps = any(
            current.start < old.end and old.start < current.end
            for old in mentions
        )
        if not overlaps:
            mentions.append(current)

    mentions.sort(key=lambda item: item.start)
    return mentions


def _build_context_for_candidate(
    text: str,
    candidate: RecognizerResult,
    mentions: list[LabelMatch],
) -> ContextEvidence:
    position_matches = _collect_position_matches(text, candidate, mentions)

    if not position_matches:
        return ContextEvidence(
            candidate_start=candidate.start,
            candidate_end=candidate.end,
            provider=ContextProvider.FIELD_ALIAS,
            status=ContextStatus.NOT_FOUND,
            reason="NO_POSITIONAL_LABEL_MATCH",
        )

    nearest_mentions = _pick_nearest_mentions(position_matches)
    nearest_roles = {mention.role for mention in nearest_mentions}

    if len(nearest_roles) > 1:
        return ContextEvidence(
            candidate_start=candidate.start,
            candidate_end=candidate.end,
            provider=ContextProvider.FIELD_ALIAS,
            status=ContextStatus.AMBIGUOUS,
            reason="MULTIPLE_NEAREST_LABEL_ROLES",
        )

    matched_mention = nearest_mentions[0]
    return ContextEvidence(
        candidate_start=candidate.start,
        candidate_end=candidate.end,
        provider=ContextProvider.FIELD_ALIAS,
        status=ContextStatus.MATCHED,
        role=matched_mention.role,
        label_start=matched_mention.start,
        label_end=matched_mention.end,
        reason="NEAREST_POSITIONAL_LABEL_MATCH",
    )


def _collect_position_matches(
    text: str,
    candidate: RecognizerResult,
    mentions: list[LabelMatch],
) -> list[tuple[int, LabelMatch]]:

    position_matches: list[tuple[int, LabelMatch]] = []

    for mention in mentions:
        if not _is_valid_label_candidate_link(
            text,
            mention,
            candidate,
        ):
            continue

        distance = candidate.start - mention.end
        position_matches.append((distance, mention))

    return position_matches


def _is_valid_label_candidate_link(
    text: str,
    mention: LabelMatch,
    candidate: RecognizerResult,
) -> bool:
    """
    Label phải nằm hoàn toàn trước candidate, không quá xa,
    không qua nhiều paragraph, và khoảng giữa chỉ là separator.

    Cho phép:
    "Label: value", "Label - value", "Label | value",
    "**Label:** value", "Label\\nvalue"
    """
    # Cũng loại trường hợp candidate overlap với chính label.
    if mention.end > candidate.start:
        return False

    distance = candidate.start - mention.end
    if distance > MAX_LABEL_DISTANCE:
        return False

    between = text[mention.end:candidate.start]
    if between.count("\n") > 1:
        return False

    return SEPARATOR_PATTERN.fullmatch(between) is not None


def _pick_nearest_mentions(
    position_matches: list[tuple[int, LabelMatch]],
) -> list[LabelMatch]:
    """
    Ưu tiên label gần nhất.
    Nếu cùng khoảng cách, ưu tiên alias dài hơn.
    """
    position_matches = sorted(
        position_matches,
        key=lambda item: (
            item[0],
            -(item[1].end - item[1].start),
        ),
    )

    best_distance = position_matches[0][0]
    nearest_mentions: list[LabelMatch] = []

    for distance, mention in position_matches:
        if distance != best_distance:
            break
        nearest_mentions.append(mention)

    return nearest_mentions
