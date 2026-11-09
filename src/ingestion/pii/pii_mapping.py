from pydantic import BaseModel


class TokenMapping(BaseModel):
    original_value: str
    token: str
    source: str
    page: int
    role: str | None = None
    candidate_start: int
    candidate_end: int

def restore_tokens(
    sanitized_text: str,
    token_mappings: list[TokenMapping],
    is_authorized: bool,
) -> str:

    if not is_authorized:
        return sanitized_text
    restored_text = sanitized_text
    
    for mapping in token_mappings:
            restored_text = restored_text.replace(
                mapping.token,
                mapping.original_value,
            )

    return restored_text


    