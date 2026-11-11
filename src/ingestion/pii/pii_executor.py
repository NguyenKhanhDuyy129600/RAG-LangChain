from uuid import uuid4

from pydantic import BaseModel
from ingestion.normalized_document import NormalizedDocument
from ingestion.pii.pii_mapping import TokenMapping
from ingestion.pii.pii_policy import PIIAction, PIIDecisionResult



class ExecutorResult(BaseModel):
    sanitized: str | None #text đã tokenize
    token_mappings: list[TokenMapping]
    review_required: bool

def build_token(role: str | None) -> str:
    safe_role = role or "UNKNOWN"
    token_id = uuid4().hex
    return f"<PII:{safe_role}:{token_id}>"

def pii_executor(document: NormalizedDocument, decision_results: list[PIIDecisionResult]) -> ExecutorResult:
    for result in decision_results:
        if result.action == PIIAction.REVIEW:
            return ExecutorResult(
                sanitized=None,
                token_mappings=[],
                review_required=True,
            )
    sanitized = document.text
    token_mappings = []
    ordered_results = sorted(
        decision_results,
        key=get_candidate_start,
        reverse=True,
    )

    for result in ordered_results:
        if result.action == PIIAction.KEEP:
            continue       
        
        if result.action == PIIAction.TOKENIZE:
            start = result.candidate_start
            end = result.candidate_end

            original_value = document.text[start:end]
            token = build_token(result.role)
            sanitized = (
                sanitized[:start]
                + token
                + sanitized[end:]
            )

            mapping = TokenMapping(
                original_value=original_value,
                token=token,
                source=document.source,
                page=document.page,
                role=result.role,
                candidate_start=start,
                candidate_end=end,
            )
            token_mappings.append(mapping)

    return ExecutorResult(
        sanitized=sanitized,
        token_mappings=token_mappings,
        review_required=False,
    )


def get_candidate_start(result: PIIDecisionResult) -> int:
    return result.candidate_start





        


        