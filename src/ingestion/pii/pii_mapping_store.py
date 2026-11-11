import json
from pathlib import Path
from uuid import uuid4

from ingestion.pii.pii_mapping import TokenMapping, restore_tokens


class TokenMappingStore:
    def __init__(self, base_dir: Path) -> None:
        # Thư mục chứa file: data/private/pii_mapping/<mapping_key>.json
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path_for(self, mapping_key: str) -> Path:
        return self.base_dir / f"{mapping_key}.json"

    def save(self, mappings: list[TokenMapping]) -> str:
        """
        Ghi list mapping ra file JSON, trả về mapping_key.
        """
        mapping_key = uuid4().hex
        path = self._path_for(mapping_key)

        payload = [mapping.model_dump() for mapping in mappings]
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return mapping_key

    def load(self, mapping_key: str) -> list[TokenMapping]:
        """
        Đọc lại list mapping theo key.
        File không tồn tại → list rỗng (fail-closed).
        """
        path = self._path_for(mapping_key)
        if not path.exists():
            raise KeyError(mapping_key)

        payload = json.loads(path.read_text(encoding="utf-8"))
        return [TokenMapping.model_validate(item) for item in payload]


if __name__ == "__main__":
    store = TokenMappingStore(Path("data/private/pii_mapping"))

    mappings = [
        TokenMapping(
            original_value="0901234567",
            token="<PII:CONTACT_PHONE:aaa111>",
            source="demo.txt",
            page=1,
            role="CONTACT_PHONE",
            candidate_start=20,
            candidate_end=30,
        ),
        TokenMapping(
            original_value="a.nguyen@gmail.com",
            token="<PII:CONTACT_EMAIL:bbb222>",
            source="demo.txt",
            page=1,
            role="CONTACT_EMAIL",
            candidate_start=40,
            candidate_end=58,
        ),
    ]

    sanitized = (
        "SĐT <PII:CONTACT_PHONE:aaa111> "
        "Email <PII:CONTACT_EMAIL:bbb222>"
    )

    key = store.save(mappings)
    print("mapping_key =", key)
    print("file        =", store._path_for(key))

    loaded = store.load(key)
    print("loaded count =", len(loaded))
    print("unauthorized =", restore_tokens(sanitized, loaded, False))
    print("authorized   =", restore_tokens(sanitized, loaded, True))
    print("bad key load =", store.load("không-tồn-tại"))
