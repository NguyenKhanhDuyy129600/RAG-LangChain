"""End-to-end PII pipeline: detect -> validate -> context -> decide -> execute."""

from dataclasses import dataclass, replace


from ingestion.normalized_document import NormalizedDocument
from ingestion.pii.executor import pii_executor, ExecutorResult
from ingestion.pii.evidence import (
    CandidateBatchEvidence,
    aggregate_candidate_evidence,
)
from ingestion.pii.context.provider import build_field_context_evidences

from ingestion.pii.mapping import TokenMappingStore
from ingestion.pii.policy import policy_decision
from ingestion.pii.validator import validate_candidate
from ingestion.pii.analyzer import analyze_pii

@dataclass
class PIIProcessingResult:
    document: NormalizedDocument | None  # sanitized doc, None when review is required
    has_pii: bool
    review_required: bool 
    mapping_key: str | None
    reason: str | None = None

def build_pii_processing_result(
    document: NormalizedDocument,
    executor_result: ExecutorResult,
    mapping_store: TokenMappingStore,
) -> PIIProcessingResult:
    """Persist token mappings and wrap the executor output into a result."""

    if executor_result.review_required:
        return PIIProcessingResult(
            document = None,
            has_pii= True,
            review_required=True,
            mapping_key=None,
            reason="PII_REVIEW_REQUIRED"
        )
    mapping_key = None
    if executor_result.token_mappings:
        mapping_key = mapping_store.save(executor_result.token_mappings)

    if executor_result.sanitized is None:
        raise ValueError(
            "sanitized cannot be None when review is not required"
        )
    sanitized_document = replace(
        document,
        text=executor_result.sanitized,
    )
    has_pii = bool(executor_result.token_mappings)
    return PIIProcessingResult(
        document=sanitized_document,
        has_pii=has_pii,
        review_required=False,
        mapping_key=mapping_key,
        reason=None,
    )

def process_pii_document(document: NormalizedDocument, analyzer, store, pii_types) -> PIIProcessingResult:
    """Run the full PII pipeline over one normalized document.

    Returns the sanitized document (or the original when no PII is found)
    plus flags describing whether PII was detected and whether human review
    is required.
    """
    text = document.text
    document_type = document.document_type
    candidates = analyze_pii(text, analyzer, list(pii_types))

    if not candidates:
        return PIIProcessingResult(
            document=document,
            has_pii=False,
            review_required=False,
            mapping_key=None,
            reason=None,
        )

    batch_evidences = []
    contexts = build_field_context_evidences(text, document_type, candidates)

    for candidate, context in zip(candidates, contexts):
        validation = validate_candidate(text, candidate)
        batch_evidences.append(
            CandidateBatchEvidence(
                candidate=candidate,
                validation=validation,
                context=context,
            )
        )
    decision_list = []
    for batch_evidence in batch_evidences: 
        evidence_assessment = aggregate_candidate_evidence(batch_evidence) 
        decision = policy_decision(evidence_assessment=evidence_assessment)
        decision_list.append(decision)
        
    executor = pii_executor(document, decision_list)
    pii_result = build_pii_processing_result(document, executor, store)
    return pii_result
    
