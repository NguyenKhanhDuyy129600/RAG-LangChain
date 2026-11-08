from dataclasses import dataclass


@dataclass
class FieldRegion:
    label_text: str
    role: str
    label_start: int
    label_end: int
    value_start: int
    value_end: int
