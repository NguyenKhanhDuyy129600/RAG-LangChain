from presidio_analyzer import RecognizerResult

from ingestion.pii.context.context_evidence import (
    ContextEvidence,
    ContextProvider,
    ContextStatus,
)
from ingestion.pii.context.field_region import FieldRegion


def find_matching_regions(
    candidate: RecognizerResult,
    regions: list[FieldRegion],
) -> list[FieldRegion]:

    matching_regions = []

    for region in regions:
        starts_inside = (
            region.value_start <= candidate.start
        )

        ends_inside = (
            candidate.end <= region.value_end
        )

        if starts_inside and ends_inside:
            matching_regions.append(region)

    return matching_regions

def build_field_context_evidence(
    candidate: RecognizerResult,
    regions: list[FieldRegion],
) -> ContextEvidence:

    matching_regions = find_matching_regions(
        candidate,
        regions,
    )

    if len(matching_regions) == 0:
        return ContextEvidence(
            candidate_start=candidate.start,
            candidate_end=candidate.end,
            provider=ContextProvider.FIELD_ALIAS,
            status=ContextStatus.NOT_FOUND,
            reason="NO_MATCHING_FIELD_REGION",
        )

    elif len(matching_regions) > 1:
        return ContextEvidence(
            candidate_start=candidate.start,
            candidate_end=candidate.end,
            provider=ContextProvider.FIELD_ALIAS,
            status=ContextStatus.AMBIGUOUS,
            reason="MULTIPLE_FIELD_REGIONS_MATCHED",
        )

    else:
        region = matching_regions[0]
        return ContextEvidence(
            candidate_start=candidate.start,
            candidate_end=candidate.end,
            provider=ContextProvider.FIELD_ALIAS,
            status=ContextStatus.MATCHED,
            role=region.role,
            label_start=region.label_start,
            label_end=region.label_end,
            reason="CANDIDATE_INSIDE_FIELD_REGION",
        )       