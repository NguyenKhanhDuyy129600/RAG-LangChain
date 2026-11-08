from ingestion.pii.context.field_registry import LabelMatch
from ingestion.pii.context.field_region import FieldRegion


def build_field_regions(
    text: str,
    labels: list[LabelMatch],
) -> list[FieldRegion]:
    regions = []

    for index, current in enumerate(labels):
        value_start = current.end

        has_next_label = (index + 1) < len(labels)
        if has_next_label:
            value_end = labels[index + 1].start
        else:
            value_end = len(text)

        regions.append(
            FieldRegion(
                current.text,
                current.role,
                current.start,
                current.end,
                value_start,
                value_end,
            )
        )

    return regions
