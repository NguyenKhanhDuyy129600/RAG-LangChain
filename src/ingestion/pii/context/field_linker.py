from field_region import FieldRegion


# def find_region_for_candidate(
#     candidate,
#     regions: list[FieldRegion],
# ) -> FieldRegion | None:
#     for region in regions:
#         start_inside = region.value_start <= candidate.start
#         end_inside = candidate.end <= region.value_end

#         if start_inside and end_inside:
#             return region

#     return None
