"""Run RAG predictions and score them with RAGAS metrics."""

import asyncio
import json
import time
from pathlib import Path

import pandas as pd
from openai import AsyncOpenAI
from ragas.embeddings.openai_provider import OpenAIEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import (
    AnswerCorrectness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    ContextRelevance,
    Faithfulness,
)

from eval.generate_qa import append_pretty_json
from ingestion.config import Settings
from pipeline.generator import ask
from pipeline.reranker import reranker
from pipeline.retriever import (
    bm25_search,
    generate_fusion_queries,
    get_all_documents,
    get_retriever,
    load_store,
    rrf_fuse,
    search,
)

# ragas.metrics.collections are not subclasses of ragas.metrics.base.Metric, so
# ragas.evaluate() rejects them. Call metric.abatch_score(inputs) directly; each
# metric requires its own input keys. The client must be AsyncOpenAI because
# collections metrics call aembed_text().

GOLDEN_PATH = Path("src/golden_dataset/clinic_qa.jsonl")
RESULTS_PATH = Path("src/golden_dataset/clinic_RAG.jsonl")

_client_kwargs = {"api_key": Settings.OPENAI_API_KEY, "timeout": 120.0, "max_retries": 5}
llm_judge = llm_factory(
    Settings.LLM_MODEL,
    client=AsyncOpenAI(**_client_kwargs))

emb_judge = OpenAIEmbeddings(
    model="text-embedding-3-small", client=AsyncOpenAI(**_client_kwargs)
)


def read_jsonl(path: Path) -> list[dict]:
    """Read a JSONL file into a list of dictionaries."""
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def collect_rag_predictions() -> None:
    """Run the RAG pipeline for unanswered golden questions and append results."""
    store = load_store()
    vector_retriever = get_retriever(store)
    all_docs = get_all_documents(store)

    done = {o.get("question", "").strip() for o in read_jsonl(RESULTS_PATH)}
    print(f"already_done={len(done)}")

    count = 0
    for obj in read_jsonl(GOLDEN_PATH):
        question = obj.get("question", "").strip()
        if not question or question in done:
            continue

        # Cohere trial key: 10 calls/minute — rerank once per question, so sleep ~7s.
        if count > 0:
            time.sleep(7)

        fusion_qrs = generate_fusion_queries(question) or [question]
        hybrid_result = None
        for qr in fusion_qrs:
            hybrid_i = rrf_fuse(
                bm25_search(all_docs, qr), search(vector_retriever, qr)
            )
            hybrid_result = hybrid_i if hybrid_result is None else rrf_fuse(hybrid_result, hybrid_i)

        rerank_result = reranker(hybrid_result or [], question)
        answer = ask(rerank_result, question).answer
        contexts = [c.page_content for c in rerank_result]

        append_pretty_json(
            RESULTS_PATH,
            {
                "question": question,
                "contexts": contexts,
                "answer": answer,
                "ground_truth": (obj.get("ground_truth") or "").strip(),
            },
        )
        done.add(question)  # Prevent duplicates within the same run.
        count += 1
        print(f"done {count}: {question[:60]}")


# Each collections metric requires its own input keys.
_METRIC_KEYS = {
    "context_relevance": ("user_input", "retrieved_contexts"),
    "faithfulness": ("user_input", "response", "retrieved_contexts"),
    "answer_relevancy": ("user_input", "response"),
    "answer_correctness": ("user_input", "response", "reference"),
    "context_precision": ("user_input", "reference", "retrieved_contexts"),
    "context_recall": ("user_input", "retrieved_contexts", "reference"),
}


def build_metrics() -> dict:
    """Instantiate RAGAS metrics with the configured judge models."""
    metrics = {
        "context_relevance": ContextRelevance(llm=llm_judge),
        "faithfulness": Faithfulness(llm=llm_judge),
        "answer_relevancy": AnswerRelevancy(llm=llm_judge, embeddings=emb_judge),
        "answer_correctness": AnswerCorrectness(llm=llm_judge, embeddings=emb_judge),
        "context_precision": ContextPrecision(llm=llm_judge),
        "context_recall": ContextRecall(llm=llm_judge),
    }
    # The default AnswerRelevancy prompt does not mention language, so the judge
    # often generates English questions. Embeddings then diverge from the
    # Vietnamese source question and answer_relevancy is artificially low.
    # Force the generated question to use the same language as the answer.
    metrics["answer_relevancy"].prompt.instruction += (
        " Write the generated question in the SAME LANGUAGE as the answer."
    )
    return metrics


async def score_all(samples: list[dict]) -> dict[str, list[float]]:
    """Score all samples for every configured metric."""
    scores: dict[str, list[float]] = {}
    for name, metric in build_metrics().items():
        keys = _METRIC_KEYS[name]
        inputs = [{k: s[k] for k in keys} for s in samples]
        print(f"--> Scoring {name} for {len(samples)} samples...")
        results = await metric.abatch_score(inputs)
        scores[name] = [
            float(r.value) if r.value is not None else float("nan") for r in results
        ]
    return scores


def evaluate_results() -> None:
    """Score samples in RESULTS_PATH and write ragas_evaluation_report.csv."""
    # Only score questions still present in the current golden set to avoid
    # mixing results from older golden versions.
    golden_questions = {
        o.get("question", "").strip() for o in read_jsonl(GOLDEN_PATH)
    }
    samples, skipped_stale = [], 0
    for obj in read_jsonl(RESULTS_PATH):
        if obj.get("question", "").strip() not in golden_questions:
            skipped_stale += 1
            continue
        samples.append(
            {
                "user_input": obj.get("question", ""),
                "response": obj.get("answer", ""),
                "retrieved_contexts": obj.get("contexts", []),
                "reference": obj.get("ground_truth", ""),
            }
        )
    if skipped_stale:
        print(f"--> Skipping {skipped_stale} stale rows not in current golden set")
    if not samples:
        print("--> No samples to score. Stopping.")
        return

    print(f"--> Scoring {len(samples)} samples (LLM Judge)...")
    scores = asyncio.run(score_all(samples))

    print("\n=================== RAGAS EVALUATION RESULT ===================")
    for name, values in scores.items():
        valid = [v for v in values if v == v]  # Drop NaN.
        mean = sum(valid) / len(valid) if valid else float("nan")
        print(f"{name}: {mean:.4f}  (n={len(valid)})")
    print("===============================================================\n")

    def preview_contexts(contexts: list[str]) -> str:
        text = " || ".join(contexts)
        return text[:150] + ("..." if len(text) > 150 else "")

    rag_records = read_jsonl(RESULTS_PATH)
    rag_by_question = {o.get("question", ""): o for o in rag_records}

    df = pd.DataFrame(
        {
            "question": [s["user_input"] for s in samples],
            "answer": [rag_by_question[s["user_input"]].get("answer", "") for s in samples],
            "ground_truth": [rag_by_question[s["user_input"]].get("ground_truth", "") for s in samples],
            "contexts_preview": [preview_contexts(rag_by_question[s["user_input"]].get("contexts", [])) for s in samples],
            **scores,
        }
    )
    output_csv = RESULTS_PATH.parent / "ragas_evaluation_report.csv"
    df.to_csv(output_csv, index=False, encoding="utf-8-sig")
    print(f"--> Saved evaluation report to: {output_csv}")


if __name__ == "__main__":
    print("=== STEP 1: Running RAG Pipeline Inferences ===")
    collect_rag_predictions()

    print("\n=== STEP 2: Running RAGAS Evaluation ===")
    evaluate_results()
