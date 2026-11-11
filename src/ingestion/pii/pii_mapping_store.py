from ingestion.pii.pii_mapping import TokenMapping


class TokenMappingStore:
    def save(
        self,
        mappings: list[TokenMapping],
    ) -> str:



    def load(
        self,
        mapping_key: str,
    ) -> list[TokenMapping]:  # pyright: ignore[reportReturnType]