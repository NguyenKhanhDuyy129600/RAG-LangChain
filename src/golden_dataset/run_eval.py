import asyncio
import json
import time
from pathlib import Path

import pandas as pd
from openai import AsyncOpenAI
from ragas.embeddings.openai_provider import OpenAIEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import (
    ContextRelevance,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
    AnswerRelevancy,
    AnswerCorrectness,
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

# Collections metrics (ragas.metrics.collections) KHÔNG phải subclass của
# ragas.metrics.base.Metric → ragas.evaluate() từ chối chúng. Cách đúng:
# gọi trực tiếp metric.abatch_score(inputs), mỗi metric cần đúng bộ key riêng.
# Lưu ý: client PHẢI là AsyncOpenAI — collections metrics gọi aembed_text().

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
    """Đọc file JSONL (mỗi dòng 1 JSON object)."""
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def collect_rag_predictions() -> None:
    """Chạy RAG pipeline cho các câu trong golden chưa có kết quả, append vào RESULTS_PATH."""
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

        # Cohere trial key: 10 calls/phút — rerank 1 lần/câu → nghỉ ~7s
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
        done.add(question)  # chặn trùng ngay trong cùng 1 lần chạy
        count += 1
        print(f"done {count}: {question[:60]}")


# Mỗi collections metric cần đúng bộ key riêng trong input dict
_METRIC_KEYS = {
    "context_relevance": ("user_input", "retrieved_contexts"),
    "faithfulness": ("user_input", "response", "retrieved_contexts"),
    "answer_relevancy": ("user_input", "response"),
    "answer_correctness": ("user_input", "response", "reference"),
    "context_precision": ("user_input", "reference", "retrieved_contexts"),
    "context_recall": ("user_input", "retrieved_contexts", "reference"),
}


def build_metrics() -> dict:
    metrics = {
        "context_relevance": ContextRelevance(llm=llm_judge),
        "faithfulness": Faithfulness(llm=llm_judge),
        "answer_relevancy": AnswerRelevancy(llm=llm_judge, embeddings=emb_judge),
        "answer_correctness": AnswerCorrectness(llm=llm_judge, embeddings=emb_judge),
        "context_precision": ContextPrecision(llm=llm_judge),
        "context_recall": ContextRecall(llm=llm_judge),
    }
    # Prompt gốc của AnswerRelevancy không nói gì về ngôn ngữ → judge hay sinh
    # câu hỏi tiếng Anh, embedding lệch hẳn câu hỏi gốc (tiếng Việt) nên
    # answer_relevancy bị kéo thấp giả tạo. Ép sinh câu hỏi cùng ngôn ngữ
    # với answer.
    metrics["answer_relevancy"].prompt.instruction += (
        " Write the generated question in the SAME LANGUAGE as the answer."
    )
    return metrics


async def score_all(samples: list[dict]) -> dict[str, list[float]]:
    scores: dict[str, list[float]] = {}
    for name, metric in build_metrics().items():
        keys = _METRIC_KEYS[name]
        inputs = [{k: s[k] for k in keys} for s in samples]
        print(f"--> Đang chấm {name} cho {len(samples)} mẫu...")
        results = await metric.abatch_score(inputs)
        scores[name] = [
            float(r.value) if r.value is not None else float("nan") for r in results
        ]
    return scores


def evaluate_results() -> None:
    """Chấm điểm các mẫu trong RESULTS_PATH và xuất ragas_evaluation_report.csv."""
    # Chỉ chấm các câu còn nằm trong golden hiện tại —
    # tránh hàng cũ của bộ golden trước lẫn vào kết quả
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
        print(f"--> Bỏ qua {skipped_stale} hàng cũ không còn trong golden hiện tại")
    if not samples:
        print("--> Không có mẫu nào để chấm. Dừng.")
        return

    print(f"--> Đang chấm {len(samples)} mẫu (LLM Judge)...")
    scores = asyncio.run(score_all(samples))

    print("\n=================== RAGAS EVALUATION RESULT ===================")
    for name, values in scores.items():
        valid = [v for v in values if v == v]  # bỏ NaN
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
    print(f"--> Đã lưu báo cáo đánh giá chi tiết vào: {output_csv}")


if __name__ == "__main__":
    print("=== STEP 1: Running RAG Pipeline Inferences ===")
    collect_rag_predictions()

    print("\n=== STEP 2: Running RAGAS Evaluation ===")
    evaluate_results()
